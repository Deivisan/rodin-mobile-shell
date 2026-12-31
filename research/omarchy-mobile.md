# Omarchy Mobile no Rodin: shell reaproveitável, kernel não

**Corte:** 2026-12-30 BRT. Alvo: Arch ARM nativo já existente no POCO X7 Pro (Rodin / MT6899 / Mali-G720 MC7), kernel vendor 6.6.166. Fonte Rodin observada no início da auditoria: [arch-lts-6.6.166-full / 55c89241](https://github.com/Deivisan/rodin-arch-kernel-6.6/tree/55c89241acd1abbf76332d0634808b003156fb66), não afirma equivalência com binário no telefone. Não é o chroot Android. Não houve acesso ao aparelho para este ensaio, nem toque em DSI, driver, Mesa global, slots ou partições. A prova de bancada usa execução AArch64 com QEMU-user no PC, não boot nativo no telefone.

## O que os projetos realmente entregam

| Projeto (fonte pinada) | Interface e evidência publicada pelo próprio projeto | Kernel: origem e limite |
|---|---|---|
| [Cube-Oakley/omarchy-mobile](https://github.com/Cube-Oakley/omarchy-mobile/tree/3887f8cd7439cd27974d2e0999fe1da9c1183869) | Camada móvel híbrida Hyprland + Quickshell: home por swipe curto, recentes por swipe e segurar, cartões para fechar/tiling, shade, leitura de bateria, lock e wvkbd. [Overlay](https://github.com/Cube-Oakley/omarchy-mobile/tree/3887f8cd7439cd27974d2e0999fe1da9c1183869/overlay/mobile) é compartilhado; [status Pixel](https://github.com/Cube-Oakley/omarchy-mobile/blob/3887f8cd7439cd27974d2e0999fe1da9c1183869/devices/pixel7pro/docs/status.md) relata boot persistente, 120 Hz e GPU no Tensor G2 / Mali-G710. | [Pixel 7 Pro](https://github.com/Cube-Oakley/omarchy-mobile/blob/3887f8cd7439cd27974d2e0999fe1da9c1183869/devices/pixel7pro/kernel/kernel-base.txt) parte de 7.3-rc2, `5225b8eec4c9bb21aecff6295fab6346a3c3738e`, com DT e patches próprios. [OnePlus 13](https://github.com/Cube-Oakley/omarchy-mobile/blob/3887f8cd7439cd27974d2e0999fe1da9c1183869/devices/oneplus13/kernel/README.md) parte do mesmo commit, mas com árvore/patches próprios SM8750; não usa os do Pixel. [OnePlus 7 Pro](https://github.com/Cube-Oakley/omarchy-mobile/blob/3887f8cd7439cd27974d2e0999fe1da9c1183869/devices/oneplus7pro/scripts/build_sm8150_kernel.sh) usa `v6.17.0-sm8150` da árvore Qualcomm/postmarketOS. |
| [Omamobile (derekross)](https://github.com/omamobile/omamobile/tree/2bb6d208089cec6a3065fc25ad08fd2048b16dae) | Melhor referência de produto empacotado: perfil móvel para o shell Omarchy, pacotes Arch ARM, bundle assinado, QA por aparelho. [Matriz](https://github.com/omamobile/omamobile/blob/2bb6d208089cec6a3065fc25ad08fd2048b16dae/docs/DEVICES.md) distingue suporte no Pixel 7 Pro de WIP. O instalador de referência **apaga userdata**: não é solução sem formatação para o Rodin. | [linux-omamobile](https://github.com/omamobile/linux-omamobile/tree/3f8b3272b8b2ac762f2079ed7589bd620e257f7f) é 7.3-rc6 mais mudanças Tensor, commits por subsistema e tags de release; última tag ordenada consultada: [kernel-2026.11.24](https://github.com/omamobile/linux-omamobile/tree/kernel-2026.11.24) → `00860bdedea46569f43602dd24fd1ca00ecb8e96`. O [OnePlus 13 comunitário](https://github.com/omamobile/omamobile/blob/2bb6d208089cec6a3065fc25ad08fd2048b16dae/device/dodge/NOTES.md) tem [fork mrlund separado](https://github.com/mrlund/linux-omarchy-mobile/tree/6cc4b65df980355e00417df3d4b7b8109e7d0d21) (`dodge-v3-20261101`), não binário do kernel desse Pixel. |
| [SergeiAug/omarchy-nothing-phone](https://github.com/SergeiAug/omarchy-nothing-phone/tree/bcc87581076bbdcf2a04db4a7b639f6bd5472db9) | Prova de outra linha nativa: transforma Quickshell Omarchy com plugins, recebe home e drawer de Derek, shade e gestos de Cube/SimonSchubert, teclado separado. Relata aceleração e touchscreen no Nothing Phone (1); não é prova de MT6899. | [PKGBUILD](https://github.com/SergeiAug/omarchy-nothing-phone/blob/bcc87581076bbdcf2a04db4a7b639f6bd5472db9/pkgs/linux-sc7280/PKGBUILD): 7.2.9.r7, árvore sc7280-mainline `b90de19446e8bdaf222380b5a1d230c006d2912a`, 41 patches para a pilha SM7325/Spacewar. |
| [modpunk/Omarchy-Phone](https://github.com/modpunk/Omarchy-Phone/tree/5425efabe3b3e0f924b4a61fdc7918c56df3d075) | Outra implementação, shell e Phone app com home, recents, shade, PIN e teclado; [port iPhone 6s](https://github.com/modpunk/Omarchy-iPhone6s) relata Hyprland + llvmpipe e UI nativa em RAM. Touch completo, Wi-Fi e carregamento confiável não foram demonstrados. | HoolockLinux para Apple A9, boot assistido; não é a linha Tensor nem Qualcomm, não oferece kernel para Rodin. |

O Omarchy desktop não define uma ABI de kernel para telefones. Nem ser ARM64, nem usar Mali da mesma família basta: DT, PMIC, clocks, firmware, bootloader e uAPI são específicos. O Tensor G2 acima usa **G710/Panthor**; o Rodin já comprovou **G720/kbase**. CIX Sky1 é outro SoC e outra referência de GPU, não kernel desses Pixels. Alterar para um kernel mainline Rodin é projeto independente, não pré-requisito para testar a UI.

## Decisão de portabilidade

1. **Testar Cube primeiro como UI.** A separação overlay/adaptador permite pular instalações e scripts de hardware. Copiar o modelo visual/gestos, não executar o instalador genérico. Antes de importar código no produto, revisar licenças por componente; o overlay usa fontes de terceiros.
2. **Usar Omamobile como referência de empacotamento.** Ops versionadas por aparelho, pacotes reversíveis e receipts separados de boot, firmware, display e UX. Preservar nossos papéis A/B, partição Arch e coorte .166; não adotar a política de partições do Pixel.
3. **Mapear capacidades, não registradores.** Entradas genéricas: Wayland/libinput, UPower, NetworkManager, PipeWire, logind e backlight. Segundo gate, adaptador Rodin para Power/DPMS, zona de dock e teclado. Não copiar helpers estrangeiros de suspensão, áudio, modem, boot, termal ou escrita em sysfs.
4. **Travar ABI de Hyprland/Quickshell.** Cube declara Hyprland 0.56 Lua + Quickshell 0.3, e o plugin `touch-fingers` precisa ser compilado para o Hyprland exato. Nosso teste ALARM usa 0.57.2; não carregar plugin 0.56 nem declarar multitoque. No pacote de bancada, Quickshell 0.3.2 advertiu que foi compilado contra Qt 6.12.0 e executa sobre Qt 6.12.1: pinar/recompilar no CI antes de uso diário.
5. **Manter Wayland-only e o desktop atual.** Mesmo se a UI iniciar, isso não dá prova de DSI, de importação DMA-BUF no kbase, de aceleração ou de toque. A saída de recuperação é encerrar o sandbox; HW real é próximo gate, com uso exclusivo do painel.

## Recibo de bancada

Host x86_64, QEMU-user AArch64 + bubblewrap, HOME, XDG, PID, D-Bus e Wayland próprios, sem rede na execução, sem XWayland e sem nó KMS/input físico. Runtime derivado da bancada Plasma por cópia reflink, sem chaveiro/home do outro teste; 31 pacotes adicionais assinados pelo ALARM, 59,75 MiB baixados / 125,62 MiB instalados (incremento em cima de uma base com Qt, não tamanho total da UI). Hyprland 0.57.2-6; Aquamarine 0.16.0-2; Quickshell 0.3.2-1; Qt 6.12.1; Mesa 26.3.3; Weston 16.0.93-1. Recurso físico de render foi limitado a nó render-only do PC em tentativas de Hyprland, nunca ao dispositivo Rodin; controle KWin virtual usa Mesa software e `udmabuf` do PC.

| Ensaio | Resultado |
|---|---|
| Hyprland headless, render node do PC, `AQ_NO_KMS_REQUIREMENT=1` | **FAIL da bancada:** `CBackend::create() failed!` antes do socket filho. |
| Hyprland aninhado em Weston 16, 610×1356, llvmpipe | **FAIL da bancada:** Weston gera saída; filho tenta bind de linux-dmabuf v4, global só v3. |
| Hyprland aninhado em KWin virtual software, 610×1356 | **FAIL da bancada:** cliente recebe formatos DMA-BUF, mas `CBackend::create()` encerra antes da sessão filha; não atribuir causa única sem reproduzir nativamente. |
| QML do Cube sobre KWin virtual software, sem Hyprland | **PASS parcial:** home mínimo, gaveta e shade desenharam; IPC confirmou abertura/fechamento. Visão de espaços vazia sem toplevels Hyprland. |
| DSI, Mali/kbase, toque real, haptics, desbloqueio e Power no Rodin | **NOT_TESTED**. |

### Evidência visual (não é captura de um telefone)

| Home mínimo | Gaveta de apps | Controles rápidos |
|---|---|---|
| <img src="../visual-qa/evidence/omarchy-mobile-20261230/omarchy-home.png" alt="Home mínimo" width="160"> | <img src="../visual-qa/evidence/omarchy-mobile-20261230/omarchy-apps.png" alt="Gaveta de apps" width="160"> | <img src="../visual-qa/evidence/omarchy-mobile-20261230/omarchy-shade.png" alt="Controles rápidos" width="160"> |

Shell QML original do commit Cube acima, fontes JetBrainsMono Nerd Font copiadas apenas para o sandbox, sem wallpapers/widgets, scripts de hardware ou serviços pessoais. Em rootfs AArch64 descartável, expor só `/dev/udmabuf` ao KWin virtual software e manter `DISPLAY` ausente. Em D-Bus privado, executar:

```sh
QT_QPA_PLATFORM=offscreen LIBGL_ALWAYS_SOFTWARE=1 kwin_wayland --virtual \
  --socket rodin-omarchy-qml --width 610 --height 1356 --output-count 1
# Em outro processo no mesmo sandbox, após existir o socket:
WAYLAND_DISPLAY=rodin-omarchy-qml QT_QPA_PLATFORM=wayland quickshell -p /lab/qml
quickshell -p /lab/qml ipc call mobile inputState
quickshell -p /lab/qml ipc call mobile apps
quickshell -p /lab/qml ipc call mobile dismiss
quickshell -p /lab/qml ipc call mobile controls
```

A importação Qt `OmarchyMobile` precisa de `overlay/mobile/kit/` mais `MobileTheme.qml`, `TouchButton.qml`, `TouchTextField.qml`, `DetailRow.qml` e `Avatar.qml` no diretório homônimo em `QML_IMPORT_PATH`. Não há motivo para executar o instalador upstream no PC. Para cada ação, aguardar a animação e capturar `Virtual-0` com `org.kde.KWin.ScreenShot2.CaptureScreen` no D-Bus privado. O [recibo de estados](../visual-qa/evidence/omarchy-mobile-20261230/states.json) conserva os estados IPC e o delta de pixels; as quatro imagens medem 610×1356, incluindo [espaços sem janelas](../visual-qa/evidence/omarchy-mobile-20261230/omarchy-spaces.png), um controle negativo. O [manifesto](../visual-qa/evidence/omarchy-mobile-20261230/SHA256SUMS) cobre hashes de imagens, versões e entradas QML. Wi-Fi, Bluetooth, volume, dock de apps, atalhos globais e previews com janelas reais não são validados por esse ensaio. As ações foram por IPC, não gestos físicos.

**Próximo gate:** comparar em uma bancada ARM64 que execute os ioctls gráficos nativamente, ou em VM de sistema com GPU virtual e renderer conhecido. Manter o shell e captura em saída virtual própria. Só depois testar na .166, ponta a ponta, por processo e com rollback, sem trocar Mesa global. Usar Ctrl/terminal apenas na bancada; na prova física avaliar navegação sem teclado, gestos concorrentes, recents e retorno ao app, visibilidade e dismissal do OSK, autenticação e wake/DPMS.

## Preparação nativa incremental (.166), 30/12 BRT

A bancada PC acima é só histórico. Na coordenação posterior, o telefone foi identificado por SSH/ECM pinado (AArch64 .166), sem usar o Android Moonstone conectado por ADB. Rodin possui EROFS, LZ4, OverlayFS, loop e `udmabuf`, mas não expõe nó DRM render. A sessão logind atual não tem seat/VT; não foi interrompida. A execução nativa precisa de lease exclusiva, monitor térmico local, UI virtual isolada e prova do socket/cliente/captura; não basta um pacote compilado.

Para não repetir cópia de dependências Qt/KWin, foram preparadas **duas imagens RO incrementais** no PC sobre a base de runtime Plasma, com pacotes ALARM previamente verificados e conteúdo mínimo. Comando de empacotamento: `mkfs.erofs -zlz4 imagem.erofs diretório`, seguida de `fsck.erofs imagem.erofs` (PASS nos dois casos).

| Artefato de preparação (não publicado como binário) | Bytes | SHA-256 |
|---|---:|---|
| QML/Quickshell runtime EROFS | 15.196.160 | `3472dfa48b77b1e8b2231a40e3e47e75dcc372263d06f668c007c2de08e2b12c` |
| Hyprland/Aquamarine runtime EROFS | 17.149.952 | `4996c1a72d01d52391ef16c4a8ab3f1665ac90c06ca112431ed461e201f168a6` |
| QA scripts/QML original, tar não comprimido | 1.658.880 | `ab4306f8953588462d9c58001bde44140be4bf501bea0a07b03b90003a26ac7e` |

Não foi feito novo teste gráfico no PC; a preparação é estática. A montagem proposta é arquivo EROFS RO em namespace privado, overlay `/usr` RO (delta QML + Hyprland opcional + base Plasma + host), bwrap com HOME, D-Bus, Wayland e namespace próprios e só `/dev/udmabuf` disponível. Sem XWayland, `/dev/dri`, Mali, input real, rede ou troca de kernel. O primeiro ensaio nativo verifica compositor Hyprland aninhado em KWin virtual; se não houver renderer/backend funcional, o segundo ensaio separado é somente QML sobre KWin, que **não** deve ser apresentado como Hyprland funcionando. Provas são capturas distintas com estado IPC, não duplicatas para atingir uma contagem.

**Estado atual: PREPARED, execução/captura nativa Omarchy NOT_TESTED.** A transferência EROFS da base Plasma passou com telemetria estável, mas o primeiro startup do KWin sofreu parada de proteção por temperatura. As janelas de hardware seguem serializadas; nenhuma transferência ou execução Omarchy foi iniciada. Não confundir sucesso de transferência/montagem ou socket KWin com liberação da interface completa.

### Primeiro ensaio físico, em monitor virtual (.166)

**PASS parcial**: QML real do Cube/Quickshell 0.3.2 foi executado no Rodin físico nativo AArch64, em KWin Virtual-0 software 450×1000, sem Mali, DSI, XWayland, input físico ou alteração do shell Umbriel. O APK/chroot não foi utilizado. Os dois EROFS (15.196.160 e 17.149.952 B) e QA final (1.669.120 B, SHA-256 `16bdc01f71383800ee55fb403bd799cce029a9a962c11c7f7367155ab5898755`) foram transferidos com integridade no transporte e hashes de binários críticos conferidos no dispositivo. A primeira tentativa Hyprland verificou os binários mas não chegou a iniciar o compositor: OverlayFS quatro camadas retornou rc32 e unidade saiu PID0. A prova QML usa três camadas; não comprova Hyprland.

| Home mínimo (sem wallpaper/app cards) | Gaveta (apps reais enumerados) | Shade (controles visuais) | Espaços vazios (controle negativo) |
|---|---|---|---|
| <img src="../visual-qa/evidence/omarchy-mobile-rodin-20261231/omarchy-home.png" width="140"> | <img src="../visual-qa/evidence/omarchy-mobile-rodin-20261231/omarchy-drawer.png" width="140"> | <img src="../visual-qa/evidence/omarchy-mobile-rodin-20261231/omarchy-shade.png" width="140"> | <img src="../visual-qa/evidence/omarchy-mobile-rodin-20261231/omarchy-spaces.png" width="140"> |

Todos os estados são distintos por pixels e correspondem à abertura IPC registrada. Home sem cards e espaços sem janelas são **limitações**; não contar como validação de recents/tiling ou seleção de aplicativos. Nenhum controle real de Wi-Fi/Bluetooth/volume, lock, toque ou app foi acionado. Veja [hashes](../visual-qa/evidence/omarchy-mobile-rodin-20261231/SHA256SUMS), [diferenças](../visual-qa/evidence/omarchy-mobile-rodin-20261231/pixel-delta.json), [sensor](../visual-qa/evidence/omarchy-mobile-rodin-20261231/thermal-qml.jsonl) e [cleanup](../visual-qa/evidence/omarchy-mobile-rodin-20261231/cleanup.txt). Durante 30s, SoC 47,652–53,753°C; bateria 36,2–36,3°C. Unidade própria terminou rc0, MainPID0, sem sessão residual. O limite térmico supervisor deste ensaio é a autorização do usuário, não alteração de proteção do kernel.

Próxima hipótese: uma imagem EROFS única de QML + Hyprland (32.337.920 B) combina os dois deltas para voltar às três camadas comprovadas, sem recópia da base Plasma. Testar backend Wayland aninhado sem dispositivo DRM real, não concluir que Hyprland funciona só pela presença dos binários.

### Hyprland nativo: contraprova no caminho software/Wayland

A imagem combinada resolveu a falha de montagem: 32.337.920 B, SHA-256 `856cd0d6e528ee04633c2f5890b0761247bdb63891b9e03a7b0e2e06d3041b00`, fsck PC PASS, arquivos críticos novamente verificados no Rodin. O Hyprland 0.57.2 começou **nativamente** em ARM64, configuração Lua validada, e conectou ao KWin virtual via Wayland. A tentativa terminou antes do socket filho com `CBackend::create() failed!`: DRM/libseat não abriu sessão (sem seatd/logind primário), e a disponibilidade de formatos DMA-BUF no host Wayland não bastou para iniciar o backend. Unidade rc11, MainPID0, pico de memória cgroup 146.911.232 B (inicialização com falha, **não** consumo de sessão funcional); SoC 47,631→55,736°C, bateria 36,4°C. Veja [diagnóstico](../visual-qa/evidence/omarchy-mobile-rodin-20261231/hypr-native-result.txt), [thermal](../visual-qa/evidence/omarchy-mobile-rodin-20261231/thermal-hypr2.jsonl) e [cleanup](../visual-qa/evidence/omarchy-mobile-rodin-20261231/hypr-cleanup.txt).

A leitura do próprio [Aquamarine v0.16.0 Wayland.cpp](https://github.com/hyprwm/aquamarine/blob/v0.16.0/src/backend/Wayland.cpp) mostra que `initDmabuf()` recebe o DRM device do feedback, prefere render node, e usa primary como alternativa. Em [Backend.cpp](https://github.com/hyprwm/aquamarine/blob/v0.16.0/src/backend/Backend.cpp), `CBackend::start()` depende de um fd DRM reaberto para criar `CGBMAllocator`, e sem allocator rejeita um backend não NULL. O KWin virtual software funciona com udmabuf, mas isso não fornece automaticamente allocator GBM a Aquamarine. As mensagens de log demonstram a falha e o código demonstra a dependência; a causa exata de toda a negociação Mesa ainda não foi isolada. Não repetir a mesma tentativa ou expor card0/card1/Mali por tentativa e erro. Próximo gate real: um caminho DRM/GBM comprovado para a ABI kbase do Rodin ou implementação/revisão de allocator software compatível em Aquamarine, separada de qualquer alteração de kernel/driver. Até lá, **Hyprland FAIL no caminho virtual software testado; QML parcial PASS, demais UX mobile NOT_TESTED**.

### Gallery3 — home real com tema, widgets e settings (captura incremental)

Novo ensaio nativo usa o mesmo EROFS, sem alterar o sistema, com o patch de IPC QA e adaptadores privados em [omarchy-native-gallery-adapter](../visual-qa/omarchy-native-gallery-adapter). O shell é o QML real do Cube; a adaptação aplica paletas/wallpapers em HOME separado, carrega widgets upstream e lista desktop entries reais. O indicador de bateria é uma leitura física passiva de capacidade/temperatura, com estado de recarga explicitamente não verificado. Não substitui Hyprland nem controla hardware.

[Galeria incremental](../visual-qa/evidence/omarchy-mobile-rodin-gallery3): home com relógio/widget e quatro apps, gaveta e bateria no shade. A rodada longa terminou rc0, com 42 capturas brutas e 33 estados visuais distintos selecionados (mais seis negativos explicitamente separados e três rejeitados). As imagens são do Rodin real (540×1200 virtual); a seleção exclui duplicatas e estados sem prova adequada.

A rodada Gallery3 registrou **33 estados visuais selecionados**: home, drawer, buscas, edição/configuração da home, shade, bateria, calendário, desempenho, notificação local D-Bus, menu de energia, Settings upstream com temas/wallpapers/fontes, páginas de rede/bateria/display/about, segurança/teclado (UI somente), Dolphin e Konsole reais e split vertical do **KWin**, não Hyprland. O menu de energia foi mostrado, não acionado; fingerprint/lock não disponível (lock probe: credential none, service false), voz/OSK, rádio, áudio, BT, sensores e GPU não validados. Três duplicatas/mislabels foram rejeitadas e seis telas de limitações mantidas fora da seleção principal. A automação inicial deixou o editor de home ao fundo de algumas Settings; identificamos/corrigimos a precedência do comando de saída com IPC real do próprio sandbox ainda durante a rodada. Isso não é defeito comprovado do shell em uso normal.

A sessão usou CPU little 3 quota 50%, 98 amostras, SoC 44,417–51,220°C, BMS 35,2–35,6°C. Encerramento voluntário rc0 / MainPID0; sem DSI/Mali ou outra sessão tocada. [Seleção e limites por captura](../visual-qa/evidence/omarchy-mobile-rodin-gallery3/selection.json) e [manifesto SHA256](../visual-qa/evidence/omarchy-mobile-rodin-gallery3/SHA256SUMS). O tema claro/fundo escolhido não foram computados nessa rodada porque as aplicações cobriam a home. A rodada curta Gallery4 confirmou as duas mudanças e substituiu quatro capturas de Settings com fundo limpo. A seleção consolidada agora contém **36 estados visuais distintos, incluindo duas telas com tema claro**.

Gallery4: sete frames reais, dos quais três estados novos (Arch wallpaper dark, home Catppuccin Latte light e Settings light) e quatro substituições de qualidade de Settings/Appearance/pickers. 25 amostras SoC 45,671–50,979°C, BMS até 35,7°C, rc0/MainPID0. A seleção consolidada não duplica os quatro estados substituídos. Todo material permanece rotulado QML/KWin nativo, não Hyprland.

### 31/12 — o caminho de renderização já passa em hardware real; Hyprland ainda não abriu

Teste isolado sobre o mesmo runtime ARM64 da galeria, no Rodin .166: **GLES 3.2 surfaceless do llvmpipe** criou um framebuffer de 32×32, desenhou e recuperou todos os pixels da cena de controle. Também criou um EGLImage com o fd de um DMA-BUF linear AR24 alocado por udmabuf; o framebuffer que usa essa imagem ficou completo e o verde gravado pelo GL foi lido do mesmo buffer. Esse segundo resultado permite tentar a integração **sem obrigar uma cópia CPU a cada quadro**. Não representa aceleração Mali, FPS, tela física, shell nem compositor carregado.

| Etapa | Resultado |
|---|---|
| Renderizar sem nó DRM com GLES 3.2 e verificar pixels de controle | PASS (llvmpipe no telefone) |
| Importar udmabuf AR24 no EGL, renderizar e validar o conteúdo exportado | PASS |
| Via alternativa de cópia com troca RGBA/BGRA e inversão vertical | PASS, útil como controle |
| Aquamarine escolher um alocador apropriado sem abrir DRM | Pendente de integração |
| Hyprland criar sessão aninhada com cliente real | Ainda não comprovado |

[Recibo nativo](../visual-qa/hyprland-native-render/native-render.txt) · [canário](../visual-qa/hyprland-native-render/canary.py) · [isolamento](../visual-qa/hyprland-native-render/isolated.sh). Unidade com CPU limitada, sem dispositivo DRI, Mali, socket de display ou rede; 43,4→44,0 °C no SoC, bateria 35,1 °C. Não houve novo print: não existia janela nessa prova. Pinos: [alocador Aquamarine](https://github.com/hyprwm/aquamarine/blob/b77d67648336223a6c8fb88844ae316e7b72b574/src/backend/Backend.cpp), [inicialização EGL](https://github.com/hyprwm/Hyprland/blob/11cbc6c577b84ffb1edf4df3fc5b6128c3ae6947/src/render/OpenGL.cpp) e [renderbuffer do Hyprland](https://github.com/hyprwm/Hyprland/blob/11cbc6c577b84ffb1edf4df3fc5b6128c3ae6947/src/render/gl/GLRenderbuffer.cpp).

**Candidato de integração experimental:** [Aquamarine e Hyprland](../packaging/omarchy-native/) agora têm patches para uma sessão privada, ativada só com `RODIN_NESTED_LINEAR=1`, `LIBGL_ALWAYS_SOFTWARE=1` e um compositor Wayland pai. O caminho escolhe somente o backend Wayland, sem abrir um seat DRM. Aloca as páginas em memfd de tamanho selado, fornece o DMA-BUF correspondente ao EGL do Hyprland e entrega as mesmas páginas ao pai como `wl_shm`. O candidato espera a conclusão GL e a liberação do buffer pelo pai; não publica um nó DRM inexistente para clientes. Máximo 4096×4096, AR24/XR24 lineares, cursor em software. [CI ARM64 isolado](../.github/workflows/omarchy-hypr-nested.yml); só produz dois binários privados e seus recibos, não altera a instalação do telefone. **Patch preparado não é teste de sessão:** a próxima prova exige executar este par exato, abrir cliente Wayland real e confirmar pixels visíveis no monitor virtual Rodin.

Aceitação preparada após o build: [sandbox](../visual-qa/hyprland-native-render/private-session.sh) e [gate de sessão](../visual-qa/hyprland-native-render/session-gate.sh). Extrair somente o artefato autenticado desse CI para prefixo isolado; verificar hash, dependências e a resolução da biblioteca do próprio pacote antes de iniciar. Reservar o lock físico e o supervisor térmico já usado, com namespace privado e parada por timeout; disponibilizar o capturador existente `capture-v0.py` junto ao gate. Nenhuma imagem passa por existir um socket: a prova requer uma saída habilitada reportada pelo Hyprland, Dolphin mapeado **pelo filho** e uma imagem inspecionada no monitor virtual do pai. Não usar a sessão principal como fallback.

### Resultado real: Hyprland iniciou no Rodin

O binário ARM64 de [CI 52890187492](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/52890187492) e a biblioteca Aquamarine candidata foram executados **no Rodin físico**, sem DRM, Mali, substituição de Mesa nem painel DSI. Hashes dos dois ELFs e resolução nativa das bibliotecas passaram. O sandbox teve dois ajustes sem modificar o código do compositor: destinos de bind no tmpfs em vez da raiz somente leitura, e aguardar o socket IPC após criar o socket Wayland.

| Prova | Evidência |
|---|---|
| Hyprland filho, saída própria WAYLAND-1 | PASS: 1280×720 @ 60 Hz reportados por Hyprland; backend Wayland aninhado |
| Dolphin real mapeado no Hyprland | PASS: `mapped=true`, `visible=true`, `acceptsInput=true`, `xwayland=false` |
| Renderização visível do filho ao pai | PASS: screenshot físico nativo do monitor virtual, pasta de teste "Rodin-native-Hyprland" claramente identificável |
| Geometria de retrato | Parcial: imagem do pai 540×960, filho ainda em paisagem e recortado; não demonstrado layout móvel inteiro |
| GPU Mali / DSI / shell Omarchy sobre Hyprland / experiência tátil | Ainda não validados por esta prova |

<img src="../visual-qa/evidence/omarchy-hyprland-rodin-20261231/hyprland-native-files.png" width="200">

[Recibos](../visual-qa/evidence/omarchy-hyprland-rodin-20261231/), [hashes](../visual-qa/evidence/omarchy-hyprland-rodin-20261231/SHA256SUMS). O cliente é Dolphin, não uma representação QML dele. A sessão independente foi encerrada: `ExecMainStatus=0`, `MainPID=0`. Não contabilizar 60 Hz como 60 FPS medidos. Nenhuma prova extra no QEMU.

**Omarchy Mobile real em retrato — PASS de execução, visual integral PARCIAL.** A sessão filha Hyprland reportou 540×960 @ 60 Hz, escala 1, e oito layers da interface Omarchy; o IPC interno abriu a gaveta e selecionou Appearance/Tokyo Night, com cliente Settings Wayland mapeado. A captura do pai mostrou a UI, mas deslocada e recortada: não entra na galeria curada. Uma tentativa posterior alterou encaixe da janela do pai e também tentou captura direta com grim: falhou, a imagem ficou preta e houve segfault no filho. Nenhuma falsa captura publicada como sucesso; as duas hipóteses agora estão desabilitadas por padrão. [Evidência técnica e limitação de densidade/cutout](../visual-qa/evidence/omarchy-hyprland-rodin-20261231/portrait/). Próximo teste independente: somente posicionamento da janela do pai, sem screencopy do filho.

**Candidate de correção de geometria:** o código upstream de Aquamarine responde a um xdg_toplevel.configure sem dimensões com 1280×720, inclusive quando o pai é uma saída móvel; isso explica uma hipótese concreta do deslocamento após trocar o modo. Novo opt-in RODIN_NESTED_SIZE escolhe a geometria desde o primeiro configure sem dimensões, e recusa tamanho inválido (17/17 casos de parser PASS). O caminho padrão e as dimensões explícitas do compositor pai permanecem intactos. O CI recompila apenas Aquamarine: Hyprland reutilizado byte a byte do run aprovado 52890187492, com hash pinado. Próxima prova física usará 500×1112 como proporção lógica aproximada da tela 1220×2712, sem screencopy próprio/forçar fullscreen. A correção física ainda está NOT_TESTED.

**Retificação cronológica (#40, #43):** os resultados FAIL/pendente anteriores são históricos e usam outras revisões. O shell não estava em Hyprland na galeria de 36 capturas sobre KWin. Depois, Hyprland abriu; a primeira sessão retrato tinha deslocamento/corte. Com Aquamarine corrigido, o [recibo de primeiro configure](../visual-qa/evidence/omarchy-hyprland-rodin-20261231/portrait-first-configure/) prova Home e gaveta na saída nativa **390×868** do compositor filho. A escala 1 pertence à saída lógica; não prova DSI nem Mali. Settings mapeou mas a imagem dessa rodada não mostra a página solicitada. Não marcar como 100%.

**Como ler Gallery3 / Sobre e Konsole (#42):** os títulos “Kernel e identidade
nativa” / “Terminal ARM64 e kernel reais” não são atestados do boot físico.
“Rodin virtual QA”, nome do SO e modelo eram etiquetas da captura; em Sobre
apenas a release do kernel vinha de uma consulta do host. O script do Konsole
imprimia os cabeçalhos e chamava uname dentro da sessão isolada. Só o novo
adaptador gera um recibo individual dessas chamadas. Nem esse recibo prova
DSI, OSK ou toque. A imagem de arquivo permanece a mesma.
