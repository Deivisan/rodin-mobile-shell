# KDE-Rodin: CI incremental de cinco targets, separado do runtime r81

Base da revisão #150: 7e611b58c456ddc8ad782f5e65627d6f022a4197. A variante manual evita recompilar KWin, o módulo ActionDrawer, o Plasma inteiro, Qt ou frameworks KDE. Usa a **mesma workflow existente** Plasma Mobile, um job ARM64, quatro builds CMake (Navigation e Folio compartilham configuração), cinco candidatos ELF separados. A branch não modifica main nem o lote3 congelado.

| Componente/patch | Commit upstream exato | Target / única saída pretendida |
|---|---|---|
| Settings #59 | cad1ef84a6780464fa2aa589667904821f9d3979 | plasma-settings / usr/bin/plasma-settings |
| Navigation #8 | 31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0 | kcm_navigation / usr/lib/qt6/plugins/plasma/kcms/systemsettings/kcm_navigation.so |
| Folio #4 | 31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0 | org.kde.plasma.mobile.homescreen.folio / usr/lib/qt6/plugins/plasma/applets/org.kde.plasma.mobile.homescreen.folio.so |
| Colors #132 / #49 | 11d97cc50dbfdbaead5b41d2145e26e1e4735d6f | kcm_colors / usr/lib/qt6/plugins/plasma/kcms/systemsettings/kcm_colors.so |
| Device Info #140 / #14 | d3896473584bce73b3de3db8d4aab691342b8a80 | kcm_about-distro / usr/lib/qt6/plugins/plasma/kcms/kcm_about-distro.so |

Os QML são incorporados nos respectivos ELF pelos CMake upstream. Verificados os CMakeLists oficiais e macros [KCMUtils 6.33](https://github.com/KDE/kcmutils/blob/v6.33.0/KF6KCMUtilsMacros.cmake) e [LibPlasma 6.8.4](https://github.com/KDE/libplasma/blob/3e0d12038f6e78a8f5f7cefeb1b1a7e5bd969f0c/PlasmaMacros.cmake); não exportar uma instalação completa de cada repositório. A receita extrai só o candidato escolhido, não cópia a stack stock, não altera metadados do apps do usuário. Navigation inclui recibo dos assets e licenças originais.

Manual, no checkout/branch novo (apenas coordenador autorizado; não foi executado):

    gh workflow run build-plasma-mobile.yml --repo Deivisan/rodin-mobile-shell --ref deivsub/kde-rodin-five-targets-ci-20261231 -f mode=pinned -f custom_ref=kde-rodin-components -f build_actiondrawer_qrc=false -f build_kwin_linear_fallback=false

O workflow_dispatch e custom_ref já existem na workflow de origem, portanto não é necessário habilitar outra workflow na main. Em execução agendada, ou sem o sentinel, os modos antigos continuam intactos. Uma imagem ARM64 do container ALARM foi resolvida do índice OCI oficial do Docker Registry: menci/archlinuxarm@sha256:b987697b6c21c9dd1ae4918ab7e71ce3e6e7ba727b213f4e6bdd22415c9bf031. Valida uname, commits upstream, patch sem fuzz, e versões principais (GCC/glibc/Qt/KF6/Plasma) contra o cohort do CI 52924837511 e plano do runtime. Se o mirror rolou para outro ABI, o job bloqueia antes de compilar, não admite fallback. Stock ALARM/Mesa pode existir apenas no container de build descartável; **nenhum pacote stock ou driver sai do artefato**. A lista efetiva completa PACKAGES.txt e hashes saem junto; não é uma reconstrução bit-idêntica assumida.

Cada diretório de saída em dist/ tem tar.zst de um único ELF AArch64, BUILDINFO, FILES.sha256, SHA256SUMS e ELF.txt (header/dynamic/versioned symbols), licenças. STATUS distingue COMPLETE_COMPILED_CANDIDATES/INCOMPLETE; em falha posterior o upload conserva os candidatos anteriores concluídos e o log/recibos, sem atribuir sucesso ao conjunto. Nenhum desses metadados atesta DSI, carregamento, ABI integral do root real ou uso diário.

## Preservação / gates antes de incorporar

- Reutilizar KWin run 52890062671 e ActionDrawer v1 52900380417 (somente referência) / v2 52924837511; ZIPs/tar/SHAs preservados. O gate real usa tar integral v2, não mero conjunto reduzido sete arquivos; 481 imports (novo QUrl::toString@Qt_6) e 134 libs. Não voltar aos 480 imports v1.
- EROFS do r81 permanece privado, exatamente 381071360 bytes SHA 4b39545b680aa2821ee03d27cfa3ad4d4daed5aef98257faad90103fdac8cc66; a composição de diagnóstico #81 tem provider exato kde-rodin-runtime=6.8.4.r81-1, não é a versão dos 5 ELF futuros. O runtime e rootfs não são enviados ao CI público. Reuso de EROFS/KWin/ABI v2 evita recompilação e evita invadir NVMe/R30.
- Umbriel não precisa de nova compilação. O release tar oficial especificado em pkgbuilds/rodin-umbriel-bin/PKGBUILD continua disponível e foi baixado/confirmado SHA 173871d73866ef311be4494f54b7e6eb96cb6b976e91f7a2a388b98c566670d1. Reutilizar o ALPM real 1.1.0-1 se sua origem/arch/metadata/hash conferirem. A receita de build-umbriel.yml é só fallback futuro, e um novo tar diferente exigiria versão/pin, não forçar o hash antigo.
- Depois de obter os 5 ELF, conferir se cada caminho já existe na união /usr privada, SONAME/DT_NEEDED/imports versionados/exports e fechamento de libs contra o alvo real, não as libs do runner; não sobrescrever root global. Compor novos artefatos num **novo** provider/pin, não alterar r81 nem inventar provider virtual. Mesa-kbase privada e rootfs ficam no ambiente autorizado; sem esses pinos nenhuma sessão promovida.
- Um ensaio físico coordenado e rollback: DSI 1220×2712, parent/foco, 3 quadros distintos, gestos/OSK, Colors/Settings/Folio/About e apps; não considerar build ou fixture Qt como prova visual/física.

Validação local: YAML parse, bash -n, guard de execução fora CI; 20 arquivos afetados dos quatro commits oficiais obtidos somente leitura e as cinco patches aplicadas sem fuzz, inclusive em sequência para o Plasma Mobile. **Nenhuma compilação ARM64 da nova variante nem dispatch ainda.**
