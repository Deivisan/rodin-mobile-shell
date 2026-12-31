# Plasma Mobile 6.8.4 — etapa nativa no Rodin (.166)

**Estado: KWin nativo iniciou socket Wayland; sessão visual ainda BLOQUEADA por pico térmico.** Não é QEMU, APK, desktop remoto de outro PC ou prova de GPU. O compositor de uso diário Umbriel continua intacto.

## Evidência

| Verificação | Resultado |
|---|---|
| Identidade ARM64 do dispositivo, kernel 6.6.166 | PASS |
| Recepção do EROFS LZ4, 381.071.360 bytes | PASS |
| Mount de loop RO privado e união RO de bibliotecas | PASS |
| 4 SHA-256 de executáveis nativos | PASS (2 tentativas) |
| KWin virtual com socket Wayland privativo | PASS (log de inicialização, não um frame) |
| Primeiro frame/launcher/settings/gestos/teclado no Rodin | NOT_TESTED: parada térmica |
| Tela física DSI, KWin standalone, GPU Mali G720/GBM | NOT_TESTED/BLOCKED |
| Capturas realmente nativas | **0**, sem usar frames da bancada PC como substitutos |

O artefato da shell é o CI Mobile 6.8.4 de 31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0. Dependências foram preparadas e validadas offline sob a chave de pacotes ALARM. A comparação com os 643 pacotes realmente presentes no Rodin identificou 570 pacotes de fechamento declarativo, 354 versões exatas reutilizáveis e 216 no nível superior privativo. Não se instalou pacote global nem substituiu Mesa-kbase/driver do aparelho. O overlay software não expõe /dev/dri, /dev/mali0, /dev/kvm ou /dev/input; o único dispositivo de gráfica permitido nesta prova era /dev/udmabuf sob grupo restrito ao processo.

## Método de baixo custo de staging

- A imagem EROFS foi construída no PC com LZ4 (cluster 4096, sem xattrs), superbloco e fsck.erofs validados no PC, SHA256 em [recibo](../visual-qa/plasma-native-20261231/runtime-erofs-lz4.sha256). O kernel em uso tem EROFS + ZIP + LZ4_DECOMPRESS. O mount é só do novo arquivo regular, não de partição.
- Transferência SSH autenticada limitada a 4 MiB/s; receptor no CPU0 little, prioridade baixa. Não se descompactaram dezenas de milhares de arquivos nem recalculou o hash do arquivo inteiro no dispositivo. Quatro hashes críticos foram verificados após mount RO ([hashes](../visual-qa/plasma-native-20261231/critical-runtime.sha256)).
- Mount namespace privado; bind RO de esqueleto e união `lowerdir=<upper-de-pacotes>:/usr` somente leitura. DBus, HOME, Wayland socket, runtime e /dev separados. KWin Wayland usando `--virtual --socket rodin-plasma-native --width 610 --height 1356 --output-count 1 --no-lockscreen --no-global-shortcuts --inputmethod /usr/bin/plasma-keyboard`, sem XWayland. Renderização solicitada software/LP_NUM_THREADS=1; o aviso de Mesa-EGL torna a identificação efetiva do rasterizador **não comprovada**, não se alegou aceleração.
- Primeira tentativa: erro de nome do ponto de bind (`/lab-session-native-image.sh` em root RO que contém `/lab-session-native.sh`); corrigido no launcher sem reconstruir/retransferir. Segunda tentativa: SHA dos quatro executáveis OK, kbuildsycoca6 iniciou, log registrou `NATIVE_WAYLAND_SOCKET_READY`. O supervisor independente parou a sessão antes de captura.
- Guard local a cada 2 s, critério operacional conservador herdado da bancada GNOME: dado inválido aborta; SoC ≥ min(55 °C, baseline + 8 °C) ou battery ≥39 °C aborta. Não é prova de proteção térmica OEM.
- Ao transferir/preparar a primeira tentativa, 47 amostras: SoC 43,092–47,668 °C, bateria ≤36,0 °C. Na segunda, SoC 46,898→55,662 °C em 2 s; supervisor encerrou exatamente o runner próprio com rc9, antes de imagem. Não houve ação em DSI, driver, slot, reboot ou sessão principal. Artefato isolado permanece para continuar após liberação térmica.

Evidências: [manifesto do delta](../visual-qa/plasma-native-20261231/runtime-package-plan.json), [leituras de temperatura](../visual-qa/plasma-native-20261231/thermal-samples.csv), [extrato do startup](../visual-qa/plasma-native-20261231/native-startup-evidence.txt).

## Próximo gate

1. Determinar causa do pico e confirmar telemetria independente em repouso; não repetir startup/capturas em loop.
2. Usar mesma imagem pronta, uma operação curta com budget de CPU e monitor local. Observar primeiro shell renderizado antes de testar captura, gestos e configurações. Não compilar no telefone.
3. Separar KWin Wayland virtual nativo, nested fullscreen sob Umbriel (fallback reversível) e KWin DRM standalone. O último ainda não tem seat logind válido (Seat vazio/VT0 observado), nem renderD disponível. Não derrubar Umbriel para adivinhar uma rota.
4. A galeria só recebe capturas distintas, reais, visíveis. Não equivaler ao estado de QEMU já documentado [separadamente](plasma-mobile-virtual-20261231.md).

## Atualização: primeiro frame nativo confirmado

**PASS em 31/12/2026 01:51 UTC.** Após autorização explícita da nova janela operacional de teste do usuário (teto SoC 90 °C, sem alteração de proteção do kernel, bateria 39 °C/dado inválido/parada em subida abrupta sustentada), o primeiro lote amplo encerrou sem PNG: runuser/PAM deslocava processos para escopos logind fora do cgroup, portanto a medição de 12,1 MiB do invólucro não representava Plasma.

A hipótese corrigida usou `setpriv --reuid=1001 --regid=990 --clear-groups` para manter o processo no cgroup exclusivo, `AllowedCPUs=0`, `CPUQuota=50%`, `LP_NUM_THREADS=1`, resolução proporcional 450×1000 e captura D-Bus **dentro do namespace privado**. A sessão aplicou BreezeDark e wallpaper Arch; ScreenShot2 retornou tela Virtual-0, QImage format16, 450×1000/stride1800. PNG inspecionado visualmente (barra/status/navegação reais; launcher ainda não aberto). Não é o painel físico DSI, nem teste de touch/GPU hardware.

- Unidade: sucesso e encerrada; ActiveState inactive, MainPID0. Runtime 15,511 s, CPU acumulada 4,610 s, memória máxima do cgroup 427,6 MiB, swap 0. Este número é conta de cgroup do teste e cache associado, não PSS exclusivo nem RAM de uma sessão diária.
- Máximo SoC 60,343 °C, bateria ≤36,2 °C. Sem parada térmica nesta execução. [Amostras](../visual-qa/plasma-native-20261231/gallery-b-thermal.csv).
- A imagem é produzida pelo Rodin real aarch64 kernel .166. O arquivo EROFS de estágio permanece; mount namespace encerrado; Umbriel, drivers, partições intactos.

![Plasma Mobile Home nativo em monitor virtual no Rodin](../visual-qa/plasma-native-20261231/01-home.png)

[PNG](../visual-qa/plasma-native-20261231/01-home.png) · [SHA256](../visual-qa/plasma-native-20261231/screenshots.sha256) · [metadados ScreenShot2](../visual-qa/plasma-native-20261231/01-home.json). Contagem agora: **1 captura nativa**; apps, tiling, gestos, KCMs e DSI continuam pendentes.

## Galeria nativa C — apps/KCMs reais e tiling

**15 capturas nativas únicas acumuladas.** Lote C: 15 PNGs capturados na saída virtual real do próprio Rodin, 14 aceitos; tentativa Light ficou byte-a-byte idêntica ao frame anterior, logo excluída. A navegação foi acionada por APIs/exec do compositor, não por toque físico — não implica que os gestos já foram testados em DSI.

| Evidência real | Imagem |
|---|---|
| Home escuro Arch | [01](../visual-qa/plasma-native-20261231/01-home.png) |
| Launcher com aplicativos disponíveis | [02](../visual-qa/plasma-native-20261231/02-launcher.png) |
| Hub de configurações | [03](../visual-qa/plasma-native-20261231/03-settings.png) |
| Navegação: botões / swipe gestures / toggle teclado | [04](../visual-qa/plasma-native-20261231/04-navigation.png) |
| Shell: animações, ocultação do painel, status / atalhos | [05](../visual-qa/plasma-native-20261231/05-shell-settings.png) |
| Teclado virtual: feedback, idiomas, navegação | [06](../visual-qa/plasma-native-20261231/06-keyboard-settings.png) |
| Informações de sistema nativas, Arch Linux ARM/Plasma 6.8.4/.166 | [07](../visual-qa/plasma-native-20261231/07-device-info.png) |
| Config de energia, sem alterar estado físico | [08](../visual-qa/plasma-native-20261231/08-power.png) |
| Notificações | [09](../visual-qa/plasma-native-20261231/09-notifications.png) |
| Hora e data | [10](../visual-qa/plasma-native-20261231/10-time.png) |
| Cores Breeze | [11](../visual-qa/plasma-native-20261231/11-colors.png) |
| Dolphin, documentos do laboratório | [12](../visual-qa/plasma-native-20261231/12-file-manager.png) |
| Konsole ARM64, saída real (inclui aviso de locale) | [13](../visual-qa/plasma-native-20261231/13-terminal.png) |
| Kalk | [14](../visual-qa/plasma-native-20261231/14-calculator.png) |
| Dolphin em cima e Konsole embaixo, KWin quick tile nativo | [15](../visual-qa/plasma-native-20261231/15-top-bottom-tiling.png) |

O frame 15 comprova duas janelas diferentes lado a lado no eixo vertical (visual top/bottom) depois da solicitação de docked mode/quick tile pelo script KWin; não comprova arraste por toque nem redimensionamento físico. A saída de Konsole exibe mensagens de locale/RT do sandbox; não confundir com falha de kernel ou de app em sessão diária.

![Dolphin e Konsole empilhados, capturados no Rodin](../visual-qa/plasma-native-20261231/15-top-bottom-tiling.png)

- Galeria C executada em unidade dedicada cgroup CPU0/50%, 1min43,230s; CPU 17,059s, pico 833,7 MiB, swap 0. Não é PSS exclusivo.
- 52 amostras: SoC 44,787–56,163 °C, bateria ≤36,4 °C, sem parada. Unidade inactive/MainPID0, mount privado encerrado. [Amostras](../visual-qa/plasma-native-20261231/gallery-c-thermal.csv).
- 14 capturas desta rodada inspecionadas visualmente e distintas por SHA. [Manifesto de hashes](../visual-qa/plasma-native-20261231/screenshots.sha256). O wallpaper comum foi derivado de `arch-linux-rodin/docs/assets/archlinux.svg` blob 5a80cc4dcb8ffbe68c3ae1b058f88f1efddcf278, sem geração de UI.

Ainda faltam DSI física, gestos/teclado funcional com toque, áudio/rede/sensores reais, aparência clara confirmada, mais configurações. Não se usam screenshots de QEMU como prova nativa.

## DSI física — tentativa nested reversível

Usuário autorizou teste curto de Plasma fullscreen sobre o Umbriel já ativo, não troca de driver/DRM direto. O monitor físico DSI-1 estava desligado, Virtual-1 focado. A preparação validou os dois outputs e preservou IDs/workspaces.

- Ação direcional `output-focus-left` falhou com `no output to the left`, antes de iniciar o filho. Rollback confirmado: Virtual-1 focado, DSI-1 desligado, ws-1/ws-2 preservados, 0 janelas filhas.
- Correção específica `output-focus-next` com exatamente dois outputs: foco/power DSI confirmado. Em seguida, KWin nested tentou `--wayland-display /lab-runtime/parent-wayland --fullscreen --socket rodin-plasma-dsi --width 813 --height 1740`, com bind de apenas um socket Wayland do Umbriel, HOME/DBus separados, sem DRM/Mali/input.
- A unidade terminou com **exit1 em 2,119 s**, 631 ms CPU e pico 113,9 MiB; único aviso gráfico registrado foi `MESA-EGL: warning: Not allowed to force software rendering when API explicitly selects a hardware device.` Nenhum socket filho/janela/captura DSI confirmado. Não atribuir causa definitiva apenas ao aviso.
- Rollback exato novamente PASS: Virtual-1 focado, DSI desligado, ws-1/ws-2 intactos, 0 janelas nested. Unidade inactive/MainPID0. SoC 48,501→46,028 °C, bateria36,6 °C, sem parada térmica. Não se encerrou Umbriel ou alterou driver/slot/kernel.
- **Conclusão:** a sessão nativa em saída virtual funciona e tem 15 capturas reais; interação física nested continua BLOCKED. Não há contador DSI positivo. KWin DRM standalone também não foi lançado, pois seat/renderD e retorno seguro ainda não foram comprovados. A próxima hipótese deve investigar o backend nested Wayland/EGL e disponibilidade de formato de buffer, não repetir a mesma tentativa ou desligar Umbriel às cegas.

### Diagnóstico adicional do backend nested

Código upstream exato [KWin v6.8.4 Wayland backend](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/backends/wayland/wayland_backend.cpp#L441) (fonte SHA f2a2085053fdfd582a998f0d299df818f6254302832ab80680a82ad0579cf6b7): `initialize()` consulta mainDevice() do linux-dmabuf do host e seleciona GpuManager::compatibleRenderDevice. `supportedCompositors()` oferece apenas OpenGL, condicionado a dma-buf + render device compatível, sem QPainter/SHM alternativo. [WaylandDisplay::initialize](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/backends/wayland/wayland_display.cpp#L220) (fonte SHA f33f32c990a4e75ef21ca56d85f6d5a9ab1b043b564c1ef59746296049599874) também retorna false silenciosamente se wl_display_connect falhar. Main device/protocolos efetivos do Umbriel não foram medidos nesta tentativa. Isso delimita as hipóteses sem declarar causa definitiva: conexão/protocólos do parent e contrato dma-buf compatível; não basta forçar KWIN_COMPOSE=Q. A sessão virtual não implica suporte ao backend nested físico.

## Galeria D — personalização e tema claro

**26 capturas nativas únicas acumuladas.** 17 PNGs retornaram do Rodin; 11 aprovados. 5 duplicatas de módulos indisponíveis e 1 rótulo incorreto (permanecia Wi-Fi, não som) descartados, não contam. A tela Wi-Fi mostra apenas UI com serviço indisponível no sandbox, não funcionamento do rádio. Configurações de bloqueio/teclado também não equivalem a lock/input físico.

| Evidência real | Imagem |
|---|---|
| Fontes e antialiasing | [16](../visual-qa/plasma-native-20261231/16-fonts.png) |
| Região e idioma | [17](../visual-qa/plasma-native-20261231/17-region-language.png) |
| Animações de janela e transições | [18](../visual-qa/plasma-native-20261231/18-animations.png) |
| Ícones disponíveis | [23](../visual-qa/plasma-native-20261231/23-icons.png) |
| Night Light | [25](../visual-qa/plasma-native-20261231/25-night-light.png) |
| Configuração de tela bloqueada | [26](../visual-qa/plasma-native-20261231/26-lockscreen-settings.png) |
| Seletor de teclado virtual | [27](../visual-qa/plasma-native-20261231/27-virtual-keyboard-selector.png) |
| UI Wi-Fi, backend isolado indisponível | [28](../visual-qa/plasma-native-20261231/28-wifi-settings.png) |
| Konsole com saída nativa limpa, kernel e documentos | [30](../visual-qa/plasma-native-20261231/30-terminal-clean.png) |
| Marcação Breeze Light real | [31](../visual-qa/plasma-native-20261231/31-light-settings.png) |
| Kalk em tema claro real | [32](../visual-qa/plasma-native-20261231/32-light-calculator.png) |

A geração Light exigiu reabrir o app após aplicar o esquema, e foi confirmada por inspeção visual; a tentativa C idêntica foi excluída. Galeria D: 99,057 s, CPU acumulada 17,396 s, pico cgroup599,2 MiB. 50 amostras SoC43,876–56,727 °C, bateria≤36,4 °C. Unidade inactive/MainPID0, [leituras](../visual-qa/plasma-native-20261231/gallery-d-thermal.csv). [Hashes de todas as capturas aceitas](../visual-qa/plasma-native-20261231/screenshots.sha256).

## Galeria E — KWin e configurações avançadas

**35 capturas nativas únicas acumuladas (meta de ≥30 atingida).** Resolução desta rodada 610×1356, proporção de celular. A rota `kcmshell6 <módulo>` abre KCMs reais que a configuração Mobile não lista. 11 arquivos retornados, 9 publicados: excluídos o módulo Wallpaper em branco e uma tela Hotspot que pode revelar credenciais, mesmo em laboratório. Não se publicam imagens com segredo potencial.

| Evidência real | Imagem |
|---|---|
| Efeitos de compositor KWin | [33](../visual-qa/plasma-native-20261231/33-wm-effects.png) |
| Áreas de trabalho virtuais | [34](../visual-qa/plasma-native-20261231/34-wm-desktops.png) |
| Comportamento de janela | [35](../visual-qa/plasma-native-20261231/35-wm-behavior.png) |
| Decorações de janela | [36](../visual-qa/plasma-native-20261231/36-wm-decoration.png) |
| Temas globais, incluindo Plasma Mobile Breeze | [37](../visual-qa/plasma-native-20261231/37-global-theme.png) |
| Ethernet: sem conexão no namespace | [39](../visual-qa/plasma-native-20261231/39-mobile-wired.png) |
| Modem celular: indisponível no namespace | [41](../visual-qa/plasma-native-20261231/41-mobile-cellular.png) |
| Aplicativos padrão | [42](../visual-qa/plasma-native-20261231/42-default-apps.png) |
| Configuração de proxy | [43](../visual-qa/plasma-native-20261231/43-network-proxy.png) |

Essas telas são KCMs reais do KWin/Plasma executados no Rodin, alguns têm layout de desktop por serem módulos standalone. Apenas sua abertura e composição visual foram verificadas; não se alterou radio, rede, quadro, GPU ou opções de driver. Nenhum desses estados indica falha/funcionamento físico de Ethernet, modem ou Wi-Fi (o namespace omite deliberadamente o system D-Bus).

- Execução E: 76,817 s, CPU 15,388 s, pico de memória cgroup 544,6 MiB. 39 amostras SoC 43,664–50,282 °C, bateria ≤36,3 °C, sem parada. Unidade encerrada inactive/MainPID0.
- [Leituras de temperatura E](../visual-qa/plasma-native-20261231/gallery-e-thermal.csv) · [35 hashes verificados](../visual-qa/plasma-native-20261231/screenshots.sha256) · [pasta de imagens](../visual-qa/plasma-native-20261231/).

Plasma Mobile Virtual **PASS** visual/launcher, apps, KCMs, tema escuro/claro e tiling top/bottom visível; DSI nested **BLOCKED**; lock real, teclado/toque, gestos, hardware e gestão de GPU continuam NOT_TESTED nesta configuração. Não é release para uso diário nem substituição de Umbriel.

## Gate DSI nested: diagnóstico confirmado pela registry Wayland

Prova curta e somente leitura, sem acender/alterar DSI, criar surface, renderizar ou tocar em drivers. Executado `wayland-info` no Rodin diretamente no parent Umbriel e na configuração bwrap idêntica (UID/GID e bind absoluto do socket parent). Ambos retornaram rc0: o socket e o namespace **não são** o motivo primário do fracasso.

| Protocolo/contrato | Parent | Mesmo sandbox |
|---|---:|---:|
| Conexão Wayland | PASS | PASS |
| wl_compositor / wl_subcompositor / xdg_wm_base | presente | presente |
| wp_viewporter / wl_seat / pointer constraints / wp_presentation | presente | presente |
| **wp_single_pixel_buffer_manager_v1** | **ausente** | **ausente** |
| zwp_linux_dmabuf_v1 | v4 | v4 |
| mainDevice | 0xE200 (/dev/dri/card0) | 0xE200; drmGetDeviceFromDevId falha (node indisponível) |

No [KWin v6.8.4 WaylandDisplay::initialize](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/backends/wayland/wayland_display.cpp#L252), a falta de single-pixel-buffer é condição fatal explícita de retorno false. Isso é uma incompatibilidade **confirmada**, não hipótese de FPS, temperatura ou posição do monitor. Mesmo corrigindo o protocolo, o próximo gate é o device compatível para dma-buf: o KWin nested só oferece OpenGL quando o render device correspondente existe. O sandbox deliberadamente não fornece card0/Mali e o Rodin ainda não apresenta renderD. Não conceder acesso KMS ou substituir driver apenas para tentar superar o gate.

Próximos passos: implementar/ativar protocolo single-pixel-buffer no Umbriel em trabalho separado; validar sua registry com a mesma consulta RO. Depois comprovar render device/dma-buf compatível antes de lançar outro nested; o KWin virtual e sua galeria de 35 provas continuam independentes. [Recibo sanitizado da registry](../visual-qa/plasma-native-20261231/parent-wayland-protocol-receipt.json).
