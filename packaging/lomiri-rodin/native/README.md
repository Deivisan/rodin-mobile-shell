# Lomiri-Rodin · caminho Arch ARM nativo, separado de Debian

Este incremento **não** instala o pacote Debian do PR #99 no Arch. O objetivo é construir objetos ELF e módulos da própria distribuição Arch ARM, em uma bancada isolada, com a mesma ABI que será usada na sessão privada do Rodin. A versão Debian continua sendo a referência empacotada que comprova viabilidade upstream, não a origem de bibliotecas de runtime.

## Resolução real do primeiro degrau

Bancos core/extra/alarm AArch64 observados em 31/12/2026 via mirror oficial de3. [Lock de versões/hashes e dependências diretas](evidence/alarm-seed-lock.json). O banco atual veio por HTTPS; a receita real deve usar verificação de assinatura do pacman e uma snapshot mantida no CI. **Não** confundir estas observações com transação pacman já resolvida.

| Componente | ALARM atual / estratégia |
|---|---|
| Qt5 / QtWayland | qt5-base 5.15.19+kde+r97-1, declarative 5.15.19+kde+r23-1, wayland 5.15.19+kde+r55-1. QtMir usa APIs privadas do Qt5; casar as três ABIs é obrigatório. |
| Qt5 Sensors | **Ausente** nos três bancos. Pin [KDE QtSensors 5.15.19](https://invent.kde.org/qt/qt/qtsensors/-/commit/8c6d11df60d4d783869c2d81568e3178f5ae75ce). PKGBUILD candidato AArch64 para resolver o primeiro bloqueio, não compilado; não instalar no aparelho. Source Debian 5.15.19-2 também foi verificado e extraído com hashes. |
| DeviceInfo | Ausente. [0.2.4](https://gitlab.com/ubports/development/core/deviceinfo/-/tree/41a4e2b50c18a4650cd3c3dae83cce72017fa74b) via source Debian 0.2.4-3 com patch de compilação fora do systemd. YAML-CPP 0.9 existe no ALARM. Compilei a biblioteca e o binário **da fonte**, x86_64 em prefixo privado, executei `device-info get GridUnit` (fallback genérico 8, não perfil Rodin). Nenhuma .deb instalada. |
| Mir | Ausente. [2.28.0](https://github.com/canonical/mir/tree/393acd89c724fe2c8797e6a50248a5ed1b6f79b6), source Debian 2.28.0-4 inclui patch libxml++5. ALARM tem libxml++-5.0 5.6.1, headers Wayland e EGL/GBM. Primeiro build `MIR_PLATFORM=wayland`, sem backend KMS, XWayland desabilitado no gate e sem Rust obrigatório; não é o build final de DSI/autenticação. |
| QtMir | Ausente. [Snapshot fb30a113](https://gitlab.com/ubports/development/core/qtmir/-/commit/fb30a113f807c1687ba91742ecb643c6ad5e7b80), Debian 0.8.0~git20260226.fb30a11-9, patches reais para Mir2.28. Ainda requer QtSensors, process-cpp, app-launch, URL dispatcher, gsettings-qt e API de aplicação **28**. Fase QtMir sem Content Hub é somente teste de compositor. Nenhum desses providers será simulado. |
| UI completa | Os 27 sources do [lock](evidence/sources-lock.json) cobrem a frente crítica + parte dos provedores de UI/serviços. Não são o fecho transacional completo de dependências: Click, AppArmor, indicators, OSK, LightDM, Content Hub, schemas e toolkit ainda exigem receitas/aceite por componente. Não há pacote próprio ARM64 pronto nem lançamento de Home nativa. |

### O que a receita faz

O `prepare-sources.py` baixa os sources indicados no índice Debian que já foi autenticado no #99, confere **tamanho e SHA256 fixados** dos .dsc/orig/patch tar e extrai o source com as correções downstream. Isso usa `dpkg-source`, não `dpkg -i`. Os quatro diretórios principais (deviceinfo, Mir, QtMir, QtSensors) foram preparados com essa ferramenta e receberam os patches. Cache de tarballs pode ser reaproveitado; arquivo divergente e árvore já existente são recusados.

O `build-native-ci.sh mir` é **somente** para container ALARM descartável AArch64 provisionado com o conjunto `core_build` do lock e dependências do pacman verificadas por assinatura. Exige versões exatas antes do build; se a distribuição já avançou, refazer snapshot de build e ABI, não dar upgrade no telefone. Compila DeviceInfo e Mir no prefixo fixo /opt/lomiri-rodin, instala primeiro via DESTDIR e examina cada artefato pelo gate de staging. Recusa arquivos fora do prefixo, ELF não-AArch64, bibliotecas protegidas de glibc, libstdc++, EGL/GL/GBM/Mesa/LLVM, links externos e unidades de serviço. Build inteiro **NOT_RUN**, não foi disparado no GitHub.

A fase `qtmir` exige os módulos **reais** de pkg-config e QtSensors, incluindo `lomiri-shell-application = 28`, depois do degrau Mir. Sem dependência retorna código 3; não fabrica PASS. Pode receber uma futura árvore privada de pré-requisitos por `RODIN_QTMIR_PREREQS_DESTDIR`, validada e sem colisões. Ainda não há essa árvore pronta.

### Barrar troca de ABI/Mesa

Qt5-base depende literalmente de `mesa` no ALARM atual; GLVND também puxa Mesa stock. A estratégia do projeto [mesa-kbase-provider](../../notes-libglvnd-mesa-kbase.md) permite stock apenas no **container de build** para headers/link; não no telefone. O resultado é um tar privado, não resolução de pacote no Rodin. Antes de usar no dispositivo, comparar o `pacman -Q` **somente leitura** do host e o `build-abi.txt` da compilação: `check.py abi mir|qtmir build-abi.txt host-abi.txt`. Glibc/GCC libs/Qt5 e demais bibliotecas ABI requeridas têm de casar; presença de mesa/llvm-libs stock ou ausência de mesa-kbase-provider/rodin-libglvnd bloqueia. Isso é um piso conservador; ainda será preciso reconciliar todos os DT_NEEDED e renderer real. Não mexer no ldconfig, não copiar libc, não alterar /usr nem ativar pacman no Rodin.

## Único teste virtual inicial, antes de QtMir/DSI

No container descartável **sem /dev/dri, /dev/input ou D-Bus do host**, preparar um compositor-pai Wayland exclusivo (socket absoluto autorizado), e executar como usuário comum:

```sh
GITHUB_ACTIONS=true RODIN_NATIVE_MIR_VIRTUAL_ONLY=1 packaging/lomiri-rodin/native/qa/gate-mir.sh /caminho/socket-pai
```

Mir força `mir:wayland` de display/input e `mir:egl-generic` de render (sem fallback KMS), socket filho privado. Dois clientes Wayland compilados com xdg-shell real produzem buffers SHM distintos, exigem configure e frame callback em cada superfície, permanecem mapeados e confirmam o driver selecionado. Timeout limitado; se faltar protocolo, socket, renderer ou frame a prova falha. O resultado é **MIR_WAYLAND_TWO_FRAME_CALLBACKS_PASS_ONLY**, não significa Home, QtMir, Mali, DSI ou APK. O cliente foi compilado x86 real com wayland-scanner e confirmou falha quando não existe socket; sessão Mir com os dois clientes **NOT_RUN**.

**Próximos blocos**: executar build nativo Mir com lock CI e duas superfícies; completar providers Qt5Sensors e UBports do QtMir; construir QtMir contra o conjunto exato e só então Lomiri. Na UI real, medir guia/gestos e favs do catálogo XDG (sem atalhos falsos), toque e lock; #99 continua a prova isolada do cutout físico. Não transplantar dados de Debian/Halium para a instalação Arch.

## QA offline

```sh
python packaging/lomiri-rodin/native/qa/test-native-gates.py -v
```

5/5 grupos (pinos, ABI, rejeição de Mesa/glibc/links/ELF, SHA e ausência de providers). DeviceInfo foi compilado a partir do source verificado em prefixo x86_64; o scanner aprovou o staging para x86 e rejeitou exatamente esse mesmo ELF quando exigido AArch64. C probe compilou e retornou código 3 com Wayland ausente. Builds de Mir/QtMir AArch64 ainda não foram executados; não há prova física.
