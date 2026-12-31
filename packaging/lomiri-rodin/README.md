# Lomiri-Rodin · candidato adicional (Ubuntu Touch/Lomiri)

**Meta:** aproveitar a interface convergente e real, com gaveta, launcher lateral e alternância por gestos do Lomiri, no Arch ARM do POCO X7 Pro. Não simular Ubuntu Touch em HTML nem importar outra ROM. A [interface do UBports](https://ubports.com/lomiri) é uma shell Wayland baseada em Mir e Qt. Este é um caminho distinto do Glacier (Qt6/Lipstick), Plasma ou Phosh. O pacote de integração chama-se **Lomiri-Rodin**; os subpacotes nativos preservam seus nomes/ABIs.

## O que existe de verdade

| Camada | Pin / evidência |
|---|---|
| Upstream estável | [Lomiri 0.6.2, commit 4722c1f](https://gitlab.com/ubports/development/core/lomiri/-/tree/4722c1fa5f79ef882cfdbfb1c8ab85324de4d0bf), release 08/09/2026. A tag 0.6.90 é linha pré-release, não o alvo do primeiro build. |
| Licenças | [COPYING](https://gitlab.com/ubports/development/core/lomiri/-/blob/4722c1fa5f79ef882cfdbfb1c8ab85324de4d0bf/COPYING), [COPYING.LGPL](https://gitlab.com/ubports/development/core/lomiri/-/blob/4722c1fa5f79ef882cfdbfb1c8ab85324de4d0bf/COPYING.LGPL), [debian/copyright](https://gitlab.com/ubports/development/core/lomiri/-/blob/4722c1fa5f79ef882cfdbfb1c8ab85324de4d0bf/debian/copyright): fontes GPL-3/GPL-3+, LGPL-3 e componentes com outras licenças. O modelo alterado é LGPL-3, preserva a licença original. Não contém componentes proprietários de ROM. |
| Pacote real ARM64 | [Debian forky 0.6.2-3](https://packages.debian.org/forky/arm64/lomiri), confirmado por InRelease assinado e SHA-256 dos índices/payloads. O binário extraído é ELF64 AArch64; depende de Qt5Quick, libqtmirserver.so.2, libmiral.so.7, libmircore.so.2 e libdeviceinfo.so.0. O backend do Lomiri **é Mir**, não um compositor wlroots. [Lock e reprodução](evidence/upstream-lock.json). |
| Dependências | Qtmir 0.8.0~git20260226.fb30a11-9, libdeviceinfo 0.2.4-3+b1 e biblioteca privada 0.6.2-3 também tiveram payload ARM64 conferido. O [source Debian](https://packages.debian.org/source/forky/lomiri) usa adaptações QtMir/Mir e Qt5.15. Isso prova um port GNU/Linux ARM64, não que a pilha possa ser ligada contra Mesa da nossa coorte ou instalada como pacote do Arch. |
| Build da variante | `build-ci.sh` é a receita de build Debian ARM64 isolado com versão+hashes verificados, patch aplicado a quilt e sufixo de pacote +rodin1. Validado dry-run/extração do source assinado e compilação dos modelos afetados. Build inteiro **NOT_RUN**; nenhuma Action foi disparada. |
| Teste da adaptação | Modelos **DeviceConfig e DisplayCutoutsModel upstream reais**, compilados em x86_64/Qt 5.15.15, libdeviceinfo 0.2.4-3+b1. Cinco testes Python end-to-end (com QMetaProperty, configuração YAML real e modelo de recortes). Repetido sobre o source Debian 0.6.2-3 + patch. **Não** é execução da shell, Mir/DSI nem prova de Waydroid. |

## Primeira correção de port

A [API oficial de display cutouts](https://docs.ubports.com/en/latest/porting/configure_test_fix/device_info/DisplayCutouts.html) aceita retângulos físicos em DeviceInfo. O código 0.6.2 de PanelItemRow e Shell usa `screenIndex === 0` para o painel primordial, sem identificar a DSI no modelo. Passar cegamente o retângulo ao primeiro monitor poderia criar um furo em monitor externo ou aplicar a geometria duas vezes.

- Gerador `profile.py` produz somente um overlay DeviceInfo **privado e inativo**. Para preparar o perfil, exige o contrato canônico do painel [4d75332](https://github.com/Deivisan/rodin-mobile-shell/blob/4d7533226026ce39920d0e8d9b225347a771b4ba/hardware/rodin/panel-profile.json) e uma **observação fornecida pelo operador** com apenas a DSI primária, index 0, retrato, modo e espaço QML físicos 1220×2712, DPR 1. Rejeita monitor virtual/externo, múltiplos monitores e 390×868 lógicos. Não verifica hardware por conta própria, não modifica a sessão ativa.
- Converte o envelope `[571,0,649,102)` em **571 0 78 102**, como QRect. Altura de barra 102px. Tema claro, escuro e expandido usam o mesmo envelope; não é diâmetro medido nem reserva de todas as bordas. `GridUnit=25` (candidato a partir da razão ~3,125 e GU de 8dp). Não impõe QT_SCALE_FACTOR global. Primeira variante permanece em retrato; paisagem/multi-output devem receber outra adaptação, não gerar recortes falsos.
- Na fonte real, as 4 Q_PROPERTY de DisplayCutoutsModel são WRITE-only. Moc Qt5.15 advertia propriedades inválidas. O patch mínimo adiciona READ + NOTIFY e orientação inicial segura (Qt::PrimaryOrientation). A mesma seleção que PanelItemRow usa passa agora pelo meta-object Qt com propriedades válidas; a prova nativa lê as três variantes de recorte, as esvazia ao desativar ou mudar a orientação, e verifica que outro nome de dispositivo não herda o perfil.
- Não há alteração de GPU, chamadas de power, lock, telephony, sensor, AppArmor, Mir KMS ou HAL. Não copiamos binários do Ubuntu Touch para o Arch base. Android app interop continua Waydroid independente.

## Reprodução e próxima janela

Use uma cópia descartável de upstream (pin literal) e o panel-profile.json da branch do contrato. Exemplo **sintético**, não captura de hardware:

```sh
P="$PWD/packaging/lomiri-rodin"
G=/caminho/lomiri-0.6.2
C=/caminho/contrato-4d75332/hardware/rodin/panel-profile.json
test "$(git -C "$G" rev-parse HEAD)" = 4722c1fa5f79ef882cfdbfb1c8ab85324de4d0bf || exit 1
git -C "$G" apply --check "$P/lomiri-0.6.2-cutouts-properties.patch" &&
git -C "$G" apply "$P/lomiri-0.6.2-cutouts-properties.patch" &&
"$P/qa/run.sh" "$G" "$C" # Qt5Core/moc, deviceinfo dev, C++17 e Python
python "$P/profile.py" "$C" "$P/qa/output-observation.example.json" "$(mktemp -d)"
```

O arquivo `profile-env.json` contém as variáveis que o **futuro processo privado** deve receber. Nunca exportar `DEVICEINFO_DEVICE_NAME=rodin` ou `GRID_UNIT_PX=25` globalmente. Não colocar YAML em /etc/deviceinfo do Arch. A observação sintética serve unicamente à QA.

**Próxima etapa:** reservar uma janela para build integrado Debian ARM64 privado (sem substituir Mesa/llvm-libs do Arch). Testar QtMir com backend Wayland aninhado num socket isolado, sem barramento do sistema, e medir renderer/formatos de buffer do Rodin. Antes de optar pela DSI, validar explicitamente a saída física e confirmar espaço QML native; se o compositor reportar 390×868, reaproveitar o contrato de projeção em um patch próprio, nunca aplicar 102 como unidade lógica. Abrir duas janelas (navegador/VLC), testar gestos reais e touch 48dp, pt_BR, orientação, lock real e serviços de áudio/rede. Waydroid só se uma superfície de APK aparecer; sem transplante Halium nem shell de outra ROM. Toda edição ocorre na camada privada.

**Resultado agora:** candidato Lomiri-Rodin preparado e verificável offline; os componentes ARM64 existem e o ajuste de perfil/modelo foi compilado/testado. A shell completa e o hardware continuam NOT_BUILT / NOT_TESTED.
