# Catacomb Rodin · candidato de laboratório

Uma sessão de telefone diferente de GNOME, Plasma e Sway: o [Catacomb](https://catacombing.org/) compõe com **Smithay** e já tem overview, troca e organização de janelas por gestos. O perfil entrega barra, gaveta tocável e teclado em português; não instala greeter, substitui a sessão padrão, altera permissões, remove apps nem inicia nada automaticamente.

| Superfície | Comportamento preparado | Limite da evidência |
|---|---|---|
| Tela | 1220×2712, retrato, 3,125× (375/120 exato), 390×868 lógicos. Reserve o topo **uma vez**, 102 px físicos → 33 lógicos. O fullscreen de 1.7.1 herda a reserva global. | A caixa Android `[571,0,649,102)` é um envelope conservador, não medição óptica. A sessão recusa saída só virtual, modo inesperado e múltiplos conectores. Sysfs não demonstra scanout. |
| Barra | 44 lógicos de altura; relógio à esquerda, bateria BMS/rede apenas com evidência atual, gaveta **Apps** à direita, centro vazio. Sem rádio, áudio ou nível de bateria fictícios. | Usa Waybar pelos protocolos de layer shell, não IPC de Sway. A aparência física não foi medida. |
| Gestos | Handle nativo de 16 lógicos (50 físicos a 3,125×). O gesto nativo de subir o handle abre o overview; nenhum atalho global captura Vol±, Power ou swipes de apps. | Alvo de aceitação: voltar ao overview, alternar duas janelas e retornar ao app, com toque Goodix no DSI. |
| Teclado | wvkbd privado, `ç/Ç` direto depois de L sem alargar a fileira. Ctrl, Esc, Tab e acentos por Compose preservados. XKB externo `br`, `pc105`. Altura inicial 264 lógicos; autoexibição depende de o app emitir text-input. | ELF ARM64 real; teste da tabela de teclas em ARM e x86. Não prova interação com um terminal/app real, nem OSK manual para apps sem text-input. |
| Gaveta | Tocar **Apps** abre Tzompantli; a lista vem do XDG da conta, não de IDs inventados. | Não altera atalhos de outros shells ou as categorias de aplicativos. |

**Por que não Maui/Cask?** O [repositório Maui Shell](https://github.com/Nitrux/maui-shell) está arquivado. O [comunicado do projeto Nitrux](https://nxos.org/news/a-modern-desktop-the-workspace-environment/) distingue Cask/Zpace dos componentes de desktop novos. Não basta empacotar MauiKit para se obter um compositor mobile mantido.

**Por que não ativar Epitaph completo?** O [painel upstream](https://git.sr.ht/~undeadleech/epitaph) permite alinhar indicadores e ocultar o centro, mas na versão fixada o drawer instancia GPS, brilho e outras funções à parte da configuração da barra. Para um primeiro teste, a barra Rodin mostra hora, host status read-only (quando disponível) e Apps; sem permissões de PinePhone/Fairphone nem suposição de modem/lanterna. Epitaph foi verificado como alternativa, não é uma dependência. Este perfil não pede `catacomb-meta`, login automático, Mesa stock nem kernel.

## Construir/verificar sem usar o aparelho

Na pasta deste README:

```sh
make test
stage=$(mktemp -d)
make stage DESTDIR="$stage"
"$stage/usr/bin/catacomb-rodin" plan
```

Em contêiner limpo **Arch Linux ARM**, com dependências de build já provisionadas, use `makepkg` em `osk/` (binário wvkbd separado do sistema) e depois aqui (perfil `any`). Nenhum teste exige instalar os pacotes com pacman no host. Para conferir os três pacotes originais, use `./verify-upstream DIRETORIO_DOS_PACOTES CHAVEIRO.gpg` com os `.sig` e o chaveiro do commit abaixo. Os dois pacotes Rodin gerados nesta bancada são **locais, sem assinatura oficial**.

## Sessão isolada, não é instrução de promoção

O mesmo pacote contém `catacomb-rodin plan`, que não tem acesso a hardware, e o modo operacional `catacomb-rodin session`, que exige explicitamente **conta de laboratório sem privilégios, seat/VT livre, programas instalados e initrc escolhido pelo operador**. O compositor stock busca exclusivamente `$XDG_CONFIG_HOME/catacomb/initrc` ou `/etc/catacomb/initrc`; o wrapper verifica a identidade do arquivo antes de abrir o seat. Não é necessária uma nova árvore XDG: os programas preservam as preferências da própria conta.

Somente no laboratório dedicado, com conta e seat já provisionados: se não existir um initrc pessoal, criar um link simbólico a `/usr/share/rodin/catacomb/initrc` sob `${XDG_CONFIG_HOME:-$HOME/.config}/catacomb/initrc`. Não usar substituição forçada. Iniciar `catacomb-rodin session` a partir do VT dedicado. O perfil não ativa, substitui ou encerra outras sessões. Para desfazer o opt-in, remover **apenas o link criado**, após encerrar a sessão.

O backend de 1.7.1 é **DRM/GBM/EGL + libseat + libinput**, sem backend headless/nested para simular DSI. Antes de promover: sessão exclusiva no seat; comprovar visibilidade/render e flip em DSI com a pilha Mesa-kbase existente; verificar barra/cutout, handle, launcher e OSK físico (ç, Ç, Ctrl-C, acentos), aplicativos em fullscreen e encerramento limpo. Com VKMS + DSI simultâneos, o wrapper aborta por falta de seletor comprovado nesta versão. Se o EGL da coorte recusar GBM, registrar o erro e manter o perfil como candidato. Nenhuma mudança de slot, módulo, rede ou display manager faz parte desta entrega.

## Origens e recibos (31/12/2026)

| Componente | Pin fonte | Artefato |
|---|---|---|
| [Catacomb](https://git.sr.ht/~undeadleech/catacomb) | `v1.7.1` → `77410c3af91f3d311b7ac7176629907a61e64de2` | ALARM do mantenedor 1.7.1-2 |
| [Epitaph](https://git.sr.ht/~undeadleech/epitaph) | `v1.5.0` → `b7bcbc0fd6870488652250e61856ee6c4100f924` | ALARM do mantenedor 1.5.0-1 (opcional; não ativado) |
| [Tzompantli](https://git.sr.ht/~undeadleech/tzompantli) | `v1.3.1` → `0b6fd11893f5e0776e52c6f21c690706aa87534f` | ALARM do mantenedor 1.3.1-2 |
| [Pacotes e keyring](https://git.sr.ht/~undeadleech/catacomb_packages) | `12c0bd20583b4648292eb40855adfa558540dd26` | [Repo aarch64 do projeto](https://catacombing.org/catacomb/aarch64/), não o oficial do Arch. 3/3 assinaturas, SHA-256 e ELF AArch64/glibc conferidos. Hashes das cargas e chaveiro em `verify-upstream`. |
| [wvkbd](https://git.sr.ht/~proycon/wvkbd) | `a7a1d7fd0af0a0bb0bb5e193eb849078ad9095a6` (release 0.21.1; o próprio binário anuncia 0.21) | `osk/PKGBUILD` + patch da variante `rodinbr`. A configuração mobintl do usuário não é alterada. |
| Waybar | ALARM extra 0.16.0-3 aarch64 no índice usado | Dependência do perfil; isso não prova render em Smithay no aparelho. |

- `make test`: 7 testes passam no host; incluem entrada instalada, geometria, rejeição de saída virtual/ambígua, recusa de init avulso, preservação do initrc alheio e tratamento do erro IPC que o upstream por vezes retorna como exit 0.
- `makepkg` real em staging, sem instalar: perfil `catacomb-rodin-0.1.0-1-any.pkg.tar.zst` SHA-256 `282c858a67ed5e5543c638ddc29f6fe551e99e999b6f45ce7a5d2467598bf05e`; `wvkbd-rodinbr-0.21.1-1-aarch64.pkg.tar.zst` SHA-256 `b832e6e0f74ead36d59e7cdc1b43c0405f0f16bdb8224d27928ed3231268c2c2`. Índices ALARM core `9461522e9f0ef73c956673134f28b7335dea6cf97f45efbb99674e2ac82c22fe`, extra `b05e8406c9bccd1b49f64c1eb630afa8a660d97a56001a7f39b0ba58a2d71595`. Teste cruzado; makepkg sem resolução/instalação de dependências.
- O ELF do OSK extraído do **pacote** tem SHA-256 `73f22f0b49f2e48fe950d19b9e737b76ced489f08b3dc546b269a6d17dcb6a67`. QEMU **user-mode** executou `--version` / `--help`; o executável de `tests/check-layout.c` validou a tabela C real e largura da fileira sob AArch64 e x86-64. Isso não conecta a compositor e não simula o hardware.
- No mesmo QEMU user-mode, o ELF **assinado** Catacomb 1.7.1 executou. `tests/check-ipc-parser` passou 6 vetores da configuração pelo parser de verdade até a recusa intencional por ausência de display (exit 101); flag inválida foi rejeitada pelo parser (exit 2). Não houve socket IPC, compositor ou DSI. A biblioteca GBM usada nesse ensaio ficou só no diretório temporário do emulador; nada foi instalado no aparelho.

## Barra por capacidades reais — revisão 0.1.0-2

O módulo Waybar `custom/rodin-status` chama `catacomb-rodin status` a cada 4 segundos. Este modo executa o exporter do [contrato Rodin 4d75332](https://github.com/Deivisan/rodin-mobile-shell/tree/4d7533226026ce39920d0e8d9b225347a771b4ba/hardware/rodin) instalado em `/usr/share/rodin-host-capabilities/export.py`; não lê snapshots soltos, não recebe dados do Android e não faz mudanças de estado. Sem o exporter, fica oculto. A integração é compatível com o staging do contrato; não incorpora uma segunda cópia do catálogo e não exige instalar o meta-pacote Catacomb.

- Bateria: 0–100% inteiro, apenas BMS atual comprovado. **0% é um valor válido**; não mostra ícone de carga a partir desse dado.
- Wi-Fi: “Wi-Fi” apenas com associação atual confirmada pelo readout nl80211 do contrato; sem barras fictícias, SSID, MAC, IP ou indicação de acesso à Internet.
- O produtor e consumidor concordam em boot/coorte/Rodin nativo, contrato, unidade e origem. Timeout (1,8 s), ausência do produtor, JSON inválido/duplicado, resultado obsoleto, origem não comprovada ou boot divergente removem o valor. O limite de 15 s deixa margem de 7 s antes da próxima atualização. Não há garantia de prazo durante suspensão/travamento do processo.
- Não se ligam radio, volume, GPS, lanterna nem brightness pela barra. O toque no botão Apps chama a mesma gaveta, sem atribuir gesto global adicional. O redimensionamento respeita o recorte e o handle de #116.

**Recibos da revisão:** o Waybar upstream [0.16.0, 1b6b8026](https://github.com/Alexays/Waybar/blob/1b6b8026a20a1c12a0a97c3c017631c0324b9991/src/modules/custom.cpp#L205) usa `hide-empty-text`, `return-type: json` e oculta erro/saída vazia. O perfil usa esse contrato real; não foi feita uma sessão Waybar/DRM de ponta a ponta.

- `make test`: 13 casos, incluindo 6 novos testes de projeção, zero real, fontes inválidas, falhas, staleness, formato e host não-Rodin.
- `tests/check-contract.py /caminho/hardware/rodin`: 4 cenários de fixture construídos pelo próprio exporter pinado, mais 1 execução do **exporter real** instalado em staging no host não-Rodin; resultado vazio como exigido. Fixtures não são medidas no POCO.
- `tests/check-visual.py`: Pango host, 14px, contraste relógio 15,08:1, leitura de host 11,25:1 e Apps 9,13:1. No pior texto de leitura (Wi-Fi · 100%) o modelo de largura mede relógio 60px, estado 97px e Apps 80px; sobram 153px em 390 lógicos e 170px em 407. A CSS solicita altura mínima de toque de 44px para Apps. São métricas reais da biblioteca de texto no fonte escolhido/fallback do host, **não** geometria final de layer shell ou foto no DSI. `tests/check-css.c` compilado e executado com GTK3 real: CSS aceito pelo GtkCssProvider sem abrir display.
- `makepkg`: revisão **0.1.0-2** gerou `catacomb-rodin-0.1.0-2-any.pkg.tar.zst`, SHA-256 `dde2021123c2db7a9e5d7ae07ac826ca6278a55a07ebf8cb7084df4f490cf67e`. CLI extraída com exporter em staging verificou saída vazia no cloud. O teclado AArch64 0.21.1-1 anterior é reutilizado byte por byte. O pacote não instala/ativa a UI no aparelho.

Teste físico pendente: medir área de toque efetiva, ver recorte, swipe e duas janelas, confirmar variação da bateria e associação sem mostrar dados desconhecidos. Se GTK/Waybar ou GBM da coorte não abrirem, preservar a sessão principal.

### Ajuste da área de toque — revisão 0.1.0-3

A altura da barra e o alvo CSS mínimo de **Apps** subiram de 44 para **48 lógicos**. Custo: 4 px lógicos verticais (~12,5 px físicos a 3,125×; apenas 0,46% do painel), recorte de 102 px e handle continuam idênticos. A largura, contraste e os 13 testes permaneceram verdes; CSS GTK3, gate do exporter (4+1) e CLI real instalada passaram novamente. Isso pede o alvo mínimo mas não atesta dimensões finais no DSI. `makepkg` gerou `catacomb-rodin-0.1.0-3-any.pkg.tar.zst` SHA-256 `ce907632fe93015ced0c7fb62783128343645b551dec75382831fbc2b66f154d`; essa revisão substitui -2, sem alterar o OSK.

## Admissão da sessão física — revisão 0.1.0-4

`catacomb-rodin preflight` é um comando **somente leitura**. Gera um JSON com os pré-requisitos e o motivo de recusa. O exit 3 significa bloqueio; 0 significa **PREREQUISITES_PRESENT**, nunca prova física.

- Confere nomes **realmente instalados** com `pacman -Qq`: `mesa-kbase-provider` e `rodin-libglvnd`, sem `mesa` stock, `mesa-amber` ou `llvm-libs`. Não resolve dependências, não instala nem substitui pacote.
- Exige GBM, vendor EGL e backend GBM do prefixo kbase documentado, com cabeçalhos ELF64 LE AArch64 ET_DYN e sem link para fora do prefixo; o JSON GLVND deve apontar para o vendor kbase absoluto. Isso não verifica a ABI inteira nem inicializa EGL.
- Exige a DSI de card0, único conector conectado, com modo 1220×2712 anunciado, nó de caractere com major/minor consistente com sysfs e nó de caractere `/dev/mali0`. Não faz open() de dispositivo, ioctl, modeset, visual ID ou flash. A presença de nó não é permissão. Em versões que mudem card/DSI, registrar e revisar esta admissão em vez de burlar.
- Confere se logind ou seatd estão ativos, sem iniciar serviço ou adicionar grupo. Não implica posse do seat ou DRM master. Conta/VT dedicado permanece necessário. No kernel sem VT, a compatibilidade da aquisição de seat pelo Smithay/libseat precisa de uma prova separada, não se deve simular `/dev/tty0`.
- Só a sessão opt-in, depois desses pré-requisitos, prepara suas variáveis de processo (`LD_LIBRARY_PATH=/opt/mesa-kbase/lib`, GLVND kbase, `PAN_KMOD_RESTRICT_TO_BACKENDS=kbase`, `PANFROST_KBASE_DEVICE=/dev/mali0`, `PANFROST_KBASE_GL_DEFAULT=panfrost`), retirando overlays de loader/driver concorrentes. Não altera ambiente global do usuário, greeter ou serviço. Ações e modo físico não são chamados pelo preflight.

**Risco técnico a conferir no primeiro ensaio:** Catacomb [src/udev.rs, versão 1.7.1](https://git.sr.ht/~undeadleech/catacomb/tree/77410c3af91f3d311b7ac7176629907a61e64de2/item/src/udev.rs) cria `GbmDevice`, `EGLDisplay` e `DrmCompositor` e negocia `Fourcc::Argb8888/Abgr8888`. O [histórico mesa-kbase](../../packaging/notes-libglvnd-mesa-kbase.md) observou primeiro visual EGL AR30; pedir outros formatos sem casar o visual deu EGL_BAD_MATCH no ensaio anterior, o que **não prova** falha do Smithay. Não alterar format list ou forçar render software sem erro reproduzido. Upstream já configura `PAN_MESA_DEBUG=noafbc` no backend.

Na próxima janela física autorizada, em uma sessão dedicada já provisionada, começar pelo preflight e guardar o JSON. A aquisição de libseat deve ser confirmada separadamente do retorno da consulta de serviços; registrar o nó DRM aberto pelo compositor, formato escolhido, erro EGL/GBM se houver, primeira janela/flip real, toque, recorte, status e encerramento. Distinguir boot/manutenção, DSI física e qualquer execução emulada. Se houver bloqueio, manter a sessão principal e registrar a causa em vez de trocar o renderer ou o dono do seat. A admissão não cria recuperação/remount/reboot.

**Provas:** `make test` 20 casos (7 adicionais), 4+1 casos com contrato, os gates prévios de CSS/contraste e parser permanecem válidos. Execução da CLI extraída do pacote -4 no cloud retornou BLOCKED/3 para runtime, ausência de pacman/provedor, DSI e seat, com `device_opened=false`, `seat_acquisition=NOT_TESTED`, `egl_gbm_initialization=NOT_TESTED`, `format_negotiation=NOT_TESTED`, `dsi_scanout=NOT_TESTED`. Não há compositor físico conectado ao ambiente desta lane.

ALPM `catacomb-rodin-0.1.0-4-any.pkg.tar.zst` SHA-256 `7f275c0ea4a491d916cd6b698dbb260ff555d641567d655dfe4a9bc57a14cf4c` (substitui -3); usa o **mesmo** `wvkbd-rodinbr-0.21.1-1-aarch64` anterior. Empacotamento real em staging, nenhuma instalação/deploy.

## Resolver ALPM antes da instalação — revisão 0.1.0-5

Dois pacotes upstream têm dependências incompletas para este alvo: Catacomb importa `libgbm.so.1` sem declarar provedor de Mesa; Tzompantli original não declara dependências de runtime, mas seu ELF importa `libEGL.so.1`, `libGL.so.1`, fontconfig/freetype, stdc++, libgcc e glibc. O perfil passou a **depender nominalmente de mesa-kbase-provider e rodin-libglvnd**, declarar os SONAMEs GBM/EGL/GL e bibliotecas faltantes, e marcar `aarch64` (em vez de any: a admissão depende de uma pilha ARM Rodin específica). Não existe fallback para provider stock.

**Resolução real, não cópia de rascunho:** `pacman -Sp --print-format "%n %v"` executado com libalpm 15, config/DB/raiz totalmente separados, índices ALARM core/extra anteriores, alarm SHA256 `b6b07e8ade4c16762a2e69a925027faf44a0734115eca9e79428bf9cd721720a` e Catacomb SHA256 `a02a3d21404e7a57063bd1dc35bfa92bcc1c6a92a5a68179fa04034f503ec65c`. Base vazia deliberada:
- -4: 238 linhas no plano, incluindo mesa 1:26.3.3-1, llvm-libs 23.1.7-4 e libglvnd stock. SHA do plano `a639b9f09794895d404d108ee2966fc5b64b304760a1e0e08073f4f61f0e55d3`.
- -5: 234 linhas, com os dois providers nominais, *zero* mesa/mesa-amber/llvm-libs/libglvnd stock. SHA do plano `edfd9c8b66d6f9c8914399918f52efaa926eb9b0a6c80328387ef338c260fb98`. Sem metadata dos providers, falha na dependência; não migra para stock.
- A DB própria contém metadata das duas receitas já existentes (extraída via `makepkg --printsrcinfo`), **não binários kbase simulados**. DB de perfil e teclado foi gerada com repo-add sobre ALPM reais. Nenhuma instalação física, e 234 é plano de raiz vazia, não quantidade de novos pacotes no POCO. Use `tests/check-alpm.py` com esses quatro bancos, pacotes reais e dois .SRCINFO dos providers; o script só resolve plano em tmp, sem fetch/install.

Conferência de ABI estática: arquivo upstream ALARM `libglvnd-1.7.1-1-aarch64.pkg.tar.xz` SHA256 `15c792ef5fa3c937693f8a581f8ced9d9b60710a4fa61bdaa5e5a16b434bee6b` é exatamente a entrada da receita rodin-libglvnd. Os SONAMEs ELF64 AArch64 `libEGL.so.1` e `libGL.so.1` cobrem todos os 108 nomes de importação EGL/GL de Tzompantli, sem dependência binária de Mesa (o vendor é resolvido dinamicamente). Catacomb requer 18 nomes GBM, todos presentes entre 38 exports do GBM stock usado **só no emulador**; o [recibo anterior do projeto](../../pkgbuilds/mesa-kbase-provider/README.md) documenta paridade de 38 símbolos kbase/stock. Não foi inspecionado o binário kbase do aparelho nesta rodada; SONAME/nomes não provam ABI inteira, vendor EGL, seat ou scanout.

ALPM final do perfil `catacomb-rodin-0.1.0-5-aarch64.pkg.tar.zst`, SHA256 `9ce89bbffc0cea9361a1b790458ce2dda195435aee80827fd60388e7418a5683`; revisões -1..-4 substituídas. OSK -1 anterior, byte por byte. 20 regressões unitárias e gate ALPM de resolução passaram. Nada instalado.

### Dependência do produtor comum empacotado — 0.1.0-6 (final)

O pacote real `rodin-host-capabilities-0.1.0-1-any.pkg.tar.zst` (SHA256 `40734ff5796763e44e6ff467f1fc928ebb87076634b5652c004863238a5b651f`) ficou disponível. Acrescentada dependência nominal `rodin-host-capabilities>=0.1.0` para que o ambiente entregue a leitura comum no caminho canônico. Nenhuma alteração do comportamento do shell/OSK, nem nova compilação do teclado.

O mesmo solver ALPM real agora incluiu o pacote comum real no repo de staging: 235 entradas (SHA do plano `d68e9e1948f6251ffefa6e983cb386f9503e68f74b9124c8cced235f9b861adc`), zero Mesa/LLVM/libglvnd stock, providers nominais e produtor selecionado. Negativos sem provider e sem pacote comum falham na dependência. O script `tests/check-alpm.py` recebe adicionalmente o ALPM do produtor antes dos .SRCINFO.

ALPM final `catacomb-rodin-0.1.0-6-aarch64.pkg.tar.zst`, SHA256 `1e867ed17fbc072b467669a132b73481b0342d7f8926199ba16d70dedb63dba5`. Substitui -1..-5; 20/20 testes continuam verdes; não foi instalado. Use com o mesmo OSK -1, sem promover runtime/DSI por resolução de dependências.
