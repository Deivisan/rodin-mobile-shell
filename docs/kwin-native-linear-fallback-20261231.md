# KWin 6.8.4 nested Wayland — candidato experimental udmabuf LINEAR

**Estado:** primeiro gate de protocolo corrigido no Rodin; segundo gate de render device confirmado; patch opt-in + testes de contrato de bancada PASS; build ARM64 CI pendente. Nenhuma alteração de driver, DRM master, pacote do dispositivo ou versão estável do Umbriel/KWin.

## Receibo pós-correção do Umbriel

Consulta somente registry, conexão direta e no mesmo sandbox absoluto do parent: rc0 em ambos. A nova build Umbriel anuncia `wp_single_pixel_buffer_manager_v1` v1 em ambos; demais requisitos de WaylandDisplay v6.8.4 presentes. O parent anuncia linux-dmabuf v4 e main device 0xe200 (card0). No sandbox, lookup de 0xe200 falha por node ausente. Inventário de dev_t via stat/sysfs, sem abrir nós DRM/Mali:

| dispositivo | dev_t | uso |
|---|---|---|
| card0 | 226:0 | primary KMS physical, não exposto |
| card1 | 226:1 | primary VKMS, não exposto |
| renderD* | ausente | sem render node dedicado |
| udmabuf | 10:258 (0x100A02) | já permitido no laboratório |
| mali0 | 10:282 | kbase char node, não exposto |

Parent feedback: tranche **target 0xe200 / flags:none**, AR24 e XR24 ambos com modifier LINEAR 0 explícito. Isso permite considerar um software allocator, mas não comprova import EGL do buffer real.

Fonte exata KWin v6.8.4 tag commit [0fc378024a1bc85c6105a347cba626e2e9051bb6](https://invent.kde.org/plasma/kwin/-/tree/0fc378024a1bc85c6105a347cba626e2e9051bb6). GpuManager cria software RenderDevice via UDMABUF e EGL_MESA_device_software; registra dev_t de udmabuf na compatibility map. A função compatibleRenderDevice consulta **dev_t exato**. Quando não há DRM nodes no sandbox, não há entrada para mainDevice 0xe200; o backend Wayland só oferta OpenGL se o device compatível existe. Portanto apenas corrigir single-pixel não permite repetir a mesma tentativa. No dispositivo não existe renderD separado; não é seguro conceder card0/KMS ou mali0 para contornar o problema.

## Candidato

[Patch](../patches/kwin/0001-explicit-nested-linear-udmabuf.patch), software-only, explicitamente ativado por `KWIN_WAYLAND_UDMABUF_LINEAR_FALLBACK=1`, exclusivamente quando:
- a rota exata de renderDevice não existe,
- o único RenderDevice disponível é o software udmabuf real do GpuManager,
- feedback parent main-device / non-scanout tem ambos os formatos AR24/XR24 com LINEAR explícito.

Em qualquer outra situação, a rota upstream não muda. O filtro usa as tranches exatas (não o agregado formats(), que pode misturar tranches quando os dois lookups retornam null). Restringe as swapchains principal/cursor e formatos expostos; desabilita direct scanout/importScanoutBuffer na rota software. Feedback que perca o contrato deixa de autorizar frames. Não abre novos devices nem amplia permissões; não modifica compositor pai ou driver. É patch para KWin **isolado**, não mudança no KWin global.

## Testes e build

- [Contrato C++](../tests/kwin-linear-fallback-contract.cpp): 16 asserts PASS no PC, compilação leve do mesmo header com Qt6Core/libdrm, sem iniciar GUI, hardware ou inferência. Positivos/negativos de device exato, scanout-only, modifier inválido, formato incompleto, main zero, opt-in desativado, presença de rota exata/hardware e duas tranches válidas. Não é build integral do compositor.
- Patch foi criado contra subset upstream v6.8.4 cujos arquivos foram lidos de fonte oficial; dry-run será executado no tar upstream completo no CI.
- Build pesado apenas CI ARM64, seguindo AGENTS: fonte oficial KDE SHA f5aab060c861f0961b747585da631d7bd781052d5096335af2afbec535daad2b, patch oficial Arch kwin 6.8.4-3 SHA 82e522e47e8eb316a6a4c75c602c32226687678d21267889bf6066900022c8f2, receita [build-kwin-linear-fallback.sh](../packaging/ci/build-kwin-linear-fallback.sh). O job manual separado da variante Plasma usa um único runner.
- Nenhum build verde prova import pelo compositor pai. Antes do próximo trial DSI: comparar PACKAGES/NEEDED/ABI/build IDs com stage atual, verificar somente software udmabuf e mínimo canário de import AR/XR LINEAR com `created/failed` em superfície dedicada (não assumir sucesso pelo anúncio), depois lease/watchdog/rollback. Não fazer stress ou acessar card0. A galeria de 35 fotos native virtual permanece comprovada, sem promover este candidato a release.

## Prova física de importação do parent (sem superfície)

**PASS** em Rodin ARM64 nativo .166: pós-correção single-pixel v1 presente em ambos os namespaces; [recibo registry e dispositivos](../visual-qa/plasma-native-20261231/post-umbriel-protocol-receipt.json). O ARM64 [programa canário](../tests/kwin-parent-dmabuf-canary.c) foi compilado no PC, ligado apenas a libwayland-client.so.0/libc.so.6; SHA256 a572526bc8e46f7e1242e4027c6120938037fd4aa1b2ae0b049bf7bdc5d8b720. Código valida feedback completo, main device card0, tranche non-scanout e ambos os mods explícitos; verifica dev_t do udmabuf existente com major/minor, aloca dois memfds selados minúsculos, usa ioctl UDMABUF_CREATE, solicita parâmetros dma-buf com create **assíncrono**, aguarda created/failed, destrói cada buffer imediatamente. Nunca cria/atacha wl_surface, não renderiza, não abre card0/Mali nem acende DSI.

| Canário | ACK real do Umbriel |
|---|---|
| AR24 64×64, stride256, LINEAR | CREATED |
| XR24 64×64, stride256, LINEAR | CREATED |

SoC antes 43,073 °C, amostra44,609 °C, depois42,493 °C; bateria35,4 °C, rc0. Imagem EROFS RO e namespace privados, montagem encerrada, lease liberado. [Recibo sanitizado](../visual-qa/plasma-native-20261231/parent-udmabuf-import-canary.json). Isso comprova import de buffers pelo parent neste tamanho e formato; **não comprova scanout, frame do KWin nested, tamanho de painel ou aceleração**. A rota de software agora dispõe de evidência real suficiente para seguir para build e ABI.

Receita leve reproduzível: use `wayland-scanner client-header` e `private-code` no XML oficial `wayland-protocols/stable/linux-dmabuf/linux-dmabuf-v1.xml`, depois `aarch64-linux-gnu-gcc --sysroot=<sysroot ARM64 isolado> -O2 -Wall -Wextra -Werror -std=gnu11 -I<sysroot>/usr/include -L<sysroot>/usr/lib -Wl,-rpath-link,<sysroot>/usr/lib parent-dmabuf-canary.c linux-dmabuf-code.c -lwayland-client -o parent-dmabuf-canary`. Execução permitida apenas com lease e watchdog, mesmo sandbox RO + socket parent + udmabuf. `--check-only` valida o feedback sem alocar. Não executar em outro dispositivo sem conferir a identidade.

Build integral ARM64 CI lançado manualmente em [run 52887404307](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/52887404307), commit d28e557c29d55e3b21dfbcd1961f61600372ebce. O candidato ainda não é instalado ou lançado no telefone; aguardar compilação, comparação ABI e novo gate leve, mantendo Umbriel e os drivers atuais.

### Admissão do binário antes da DSI (sem executar o candidato)

A ferramenta [kwin-fetch-dsi-candidate.py](../tools/kwin-fetch-dsi-candidate.py) aceita **somente** o run e commit acima, depois de concluído com sucesso. Requer um stage privado com os hashes do runtime virtual já validado. Confere o digest SHA-256 externo do Actions, o SHA do tar interno, os pinos da fonte/patch no BUILDINFO e extrai só os arquivos regulares `usr/bin/kwin_wayland` e `usr/lib/libkwin.so.6.8.4`. Não instala pacotes, não inicia o KWin e não troca o Mesa. A [checagem de ELF](../tools/kwin-candidate-abi.py) confere arquitetura ARM64, build IDs, marcador de opt-in, SONAME/NEEDED, os símbolos exportados pela biblioteca e se os imports fortes, inclusive versionados, resolvem no conjunto do stage. Uma falha bloqueia a liberação, sem gravar o diretório final.

Com o baseline fixado: o par original **foi rejeitado** como candidato por não conter o patch; o teste separado de referência resolveu **164 bibliotecas** no stage. Isto é teste da ferramenta e **não** é recibo de que o candidato compilou ou suportou a tela física. O primeiro ensaio no Rodin ainda deve verificar a ABI no namespace real, adquirir lease de DSI, vigiar telemetria e provar janela e rollback.

O primeiro CI terminou em **19min34s**, retorno verde e digest Actions `a1737052fbd1be7da4ac40b29b0c2c82b10ae12cc468cac81cc821a56d2a7744`. **Reprovado para DSI**: comparado com a build distro, os dois ELF adicionaram arestas DT_NEEDED (uma biblioteca nova na árvore carregada, `libxcb-xinerama.so.0`), e o libkwin deixou de exportar 14 símbolos. O head, o digest do ZIP, a soma do tar e a arquitetura conferem. A referência usa GCC/glibc/Qt nas mesmas versões, mas makepkg compila com flags de distro, `--as-needed`, sem LTO; a primeira receita forçava Release e não passava essas flags. Não se iniciou o candidato no Rodin. A segunda receita alinha os flags e não força build type, mantendo o hash de origem, o patch, os dois ELF permitidos e o bloqueio de incompatibilidades intactos.

Run corrigido (sem duplicar o anterior concluído): [52890062671 · 089650a](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/52890062671). A ferramenta de admissão agora fixa apenas este run v2.

**CI v2 + ABI: PASS.** O run corrigido fechou verde; o conferidor recuperou o artefato exato 18298614737 e verificou SHA256 externo e interno, fonte, patch, marcadores, AArch64, SONAME, DT_NEEDED e conjunto de exports sem perdas. **As 164 dependências transitivas coincidem** com a referência. O [recibo ELF](../visual-qa/plasma-native-20261231/kwin-candidate-ci-v2-abi.json) contém hashes e build IDs dos quatro ELF. Teste ARM64 do mesmo helper: 16 assertions PASS. O primeiro CI (v1) permanece rejeitado para DSI; o binário deste CI (v2) é candidato aprovado para um ensaio nativo controlado, **não** uma demonstração de tela física nem uma instalação global.

**Primeiro ensaio físico v2 — prova parcial, ainda não aprovado como sessão interativa.** Pinos SHA dos dois ELF no Rodin PASS, loader e versão `kwin 6.8.4` PASS, DSI ligada/focada PASS, retorno de foco/DPMS/workspaces PASS. Sessão isolada encerrou após 31,373s (rc1; CPU 14,557s; pico de memória 618,6M). O guard anterior não observou o socket/FIFO de controle a tempo, não registrou janela exata nem capturou frame; o único aviso Mesa também ocorre nos testes virtuais bem-sucedidos. Pico SoC 52,304°C com bateria 35,2°C. O usuário relatou ter visto o Plasma, mas com lentidão de animações; pode ter sido uma apresentação transitória antes da conclusão do gate. Não cabe descartar a observação humana nem alegar comprovação de usabilidade baseada nela. [Recibo do teste físico](../visual-qa/plasma-native-20261231/kwin-candidate-ci-v2-dsi-trial.json). Falta diferenciar espera de inicialização, negociação parent e compositor pronto. Próximo teste deve instrumentar essa fronteira e medir CPU/performance com efeitos leves; não repetir o mesmo ensaio.

### DSI nativa: janela e interação comprovadas; qualidade reprovada

O diagnóstico separou um erro do piloto: KWin abriu o listener privado `wayland-0` (não o nome solicitado pelo launcher); inode do socket foi verificado nos FDs do mesmo processo da janela fullscreen DSI e o alias privado permitiu completar o FIFO e a captura. O binário e libkwin em execução correspondem aos SHA do CI v2. O usuário testou fisicamente e o retorno foi **muito lento, com animações/efeitos e painel rápido ruins**. O unit finalizou RC0 depois de 205,529s e restaurou a sessão anterior. O guard externo ainda retorna RC1 por ausência da mensagem de log do ramo do fallback; o marcador existe no ELF, mas a escolha do ramo interno não ficou provada. Não confundir isso com a evidência independente de janela, frames e interação no painel físico.

| Evidência real do Rodin: sessão nested em tela cheia | Resultado |
| --- | --- |
| <img src="../visual-qa/plasma-native-20261231/dsi-quick-settings-portrait-breakpoint.png" width="300" alt="Painel rápido estreito em retrato"/> | <img src="../visual-qa/plasma-native-20261231/dsi-wifi-window-docked-profile.png" width="300" alt="Configurações Wi-Fi com perfil docked"/> |
| Quick settings cortado: modo paisagem selecionado apesar de tela em retrato. | Configurações flutuantes: HOME do ensaio herdou `convergenceModeEnabled=true`. |

As capturas são do compositor filho na janela fullscreen verificada em DSI-1, não QEMU nem captura do framebuffer DRM. O [recibo nativo](../visual-qa/plasma-native-20261231/kwin-native-dsi-interactive-v2.json) registra renderer real (`llvmpipe`, Mesa26.3.3, GLES3.2; FDs udmabuf e memfd; sem nós DRM/Mali no namespace). Usava dois CPUs (0–1, cluster de menor frequência) e orçamento combinado de 150%; llvmpipe duas threads e Qt Quick em software. Uma amostra de 4s ociosos não teve throttling; nem FPS nem frametime foram medidos durante gestos. Em 60Hz, só o buffer filho 813×1808 corresponde a ~88,2 Mpixels/s, antes da escala e composição adicional do pai em 1220×2712 (~198,6 Mpixels/s). Não é medida de gargalo, mas explica o custo provável de rasterizar via CPU em duas etapas.

No QML exato `ActionDrawer.qml`, retrato exige também `width <= Kirigami.Units.gridUnit*35`; na captura a largura lógica 813 seleciona a alternativa Landscape e sua largura pensada como `(6*gridUnit*quickSettingsColumns)+gridUnit`. Corrigir o perfil handset herdado e o breakpoint para o Rodin, preservando dock/landscape, é uma frente distinta da aceleração. Os botões de rádio/bateria/áudio mostram estado do sandbox, sem acesso ao D-Bus do sistema, e não são medições de hardware. O próximo ensaio compara CPU-only sem mudar layout/efeitos; depois valida a adaptação de QML/handset separadamente. Não substituir Mesa nem conceder nós DRM ao nested.

**Perfil visual handset — candidato offline.** [Patch QML](../patches/plasma-mobile/0001-rodin-handset-portrait-drawer.patch) só será sobreposto no runtime privado do Rodin (sem mudar o Plasma global): estende a regra upstream para o formato estreito de handset (até 1220 lógico, proporção ≥1,8 e sem convergence/docked). O perfil experimental também precisa desligar `convergenceModeEnabled` no HOME isolado, ao contrário do HOME reutilizado para a prova anterior. SHA original do arquivo `b5b9338a23aee502d7a57687754b862d97df71766fa31c4355adfbbdb92645fb`; SHA do candidato `f9053f885424380adfc075c13e0b1af44267329bc8df38f40fd8c1f644662e52`. O [teste Bun](../tests/rodin-handset-actiondrawer.test.ts) extrai as expressões QML reais: 11/11 PASS (813×1808 e 1220×2712 retrato, virtual anterior, rotação, dock, tablet, dois tamanhos de gridUnit e limite original); parser `qmlformat` PASS. **Não é prova visual** e não corrige sozinho informações indisponíveis nem desempenho do renderer. Ainda falta comparar a nova captura física do painel, rótulos e janela maximizada contra a anterior.

Comando: `RODIN_PATCHED_QML=<candidato isolado> bun test tests/rodin-handset-actiondrawer.test.ts`. O CPU-only projetado amplia affinity para 0–7, orçamento a 400% e llvmpipe a quatro threads mantendo a resolução, tema e configuração de efeitos anteriores; a primeira tentativa de preparação desse perfil não iniciou compositor porque o DSI perdeu power/foco, com rollback PASS. Nenhum resultado de desempenho foi extraído dessa tentativa.

### Correções visuais físicas e gate Mali

O ensaio **CPU-wide** abriu com afinidade 0–7, quota de quatro CPUs e quatro threads llvmpipe; mesmo renderer/resolução/efeitos. Encerrou cedo após 66,650s, porque a próxima etapa autorizada era o perfil visual handset. O teste passivo teve períodos principalmente ociosos; não se mediu FPS de gestos equivalentes. Cafeína temporária (IPC Noctalia) foi ativada para manter DSI e desativada no rollback, que passou. A lentidão de movimentos continuou também no teste de handset com CPU-wide, conforme o usuário. Separar UX de CPU é essencial.

O perfil **handset** foi aplicado apenas no HOME e na montagem privada: `convergenceModeEnabled=false`, ActionDrawer QML pinado, `qmldir` privado sem a linha `prefer :/...` (necessário para usar os arquivos QML de disco em vez do recurso compilado; todas as referências existem), cache QML de disco desabilitado. A tela mostrou uma melhora real no Rodin, confirmada pelo usuário e pela imagem do gesto de painel expandido. Cores/gestos do sistema global não foram alterados.

| Antes | Depois (painel expandido) |
| --- | --- |
| <img src="../visual-qa/plasma-native-20261231/dsi-quick-settings-portrait-breakpoint.png" width="300"/> | <img src="../visual-qa/plasma-native-20261231/dsi-handset-portrait-corrected.png" width="300"/> |
| Coluna estreita, textos truncados. | Largura completa e seis colunas; rótulos completos, Docked Mode Off. |

| Evidência adicional | Resultado |
| --- | --- |
| <img src="../visual-qa/plasma-native-20261231/dsi-handset-home.png" width="250"/> | Home e wallpaper Arch, tema escuro. |
| <img src="../visual-qa/plasma-native-20261231/dsi-handset-pinned-icons-missing.png" width="250"/> | Ainda há ícones ausentes no estado recolhido; não tratar o painel como 100%. |
| <img src="../visual-qa/plasma-native-20261231/dsi-handset-telegram-splash.png" width="250"/> | Telegram chega ao splash maximizado; usuário relatou desaparecimento. Processo próprio continuou vivo (25 threads, ~310MiB RSS, Qt6 Wayland mapeado). Sem crash demonstrado; namespace sem rede e D-Bus do sistema, não há login/validação online. |

**Gate Mali/GBM/GLES PASS no hardware real.** [Canário ARM64](../tests/kwin-kbase-egl-parent-canary.c) SHA `bd014968f77178d854483b43d74ab75328b64ed1f1d8fb71fcee4b575e32cb34`, usou a rota descrita na [auditoria do KWin/kbase](https://github.com/Deivisan/rodin-mobile-shell/blob/1d0f2cc/docs/research/kwin-rodin-kbase-acceleration-20261231.md). O Mesa-kbase existente e dispatcher GLVND foram pinados por SHA; bind RO, sem trocar bibliotecas globais. Card0 aberto sem DRM master, o Umbriel permaneceu master antes/depois. Canário v1 provou EGL acelerado mas recebeu EINVAL em allocate; a [fonte Mesa exata](https://github.com/Alhkxsj/mesa/blob/2f7cea2a59289c95cf52a50f6b6495ee5ab23308/src/gbm/main/gbm.c#L539-L549) rejeita expressamente modificar usage `GBM_BO_USE_LINEAR` junto a uma lista explícita de modifiers. Canário v2 replica flags de KWin (RENDERING + modifier 0 explícito, sem flag redundante). No Rodin, renderer Mali-G720 MC7 (Panfrost), dois BO AR24/XR24 64×64 pitch256 offset0 modifier LINEAR; ambos red/green readback verificados + `glFinish` + async CREATED do parent. Nenhum fault novo, pico amostrado 46,559°C e bateria 36,2°C. Gate não cria superfície, não prova release de apresentação/sincronização implícita, nem o compositor KWin usando Mali. Precisamos provar esses pontos separadamente antes da sessão hardware.

[Recibo consolidado com SHAs/estados](../visual-qa/plasma-native-20261231/kwin-handset-cpu-gpu-gates.json).

### KWin acelerado pela Mali na DSI — marco real

A [fonte Mesa CSF exata](https://github.com/Alhkxsj/mesa/blob/2f7cea2a59289c95cf52a50f6b6495ee5ab23308/src/gallium/drivers/panfrost/pan_csf.c#L1143-L1169) mostra que `PAN_MESA_DEBUG=sync` espera a conclusão de cada submit da fila kbase e diagnostica falhas. É adequado apenas para **prova síncrona de diagnóstico**, não como perfil final nem promessa de desempenho. O [segundo canário ARM64](../tests/kwin-kbase-presentation-canary.c) SHA `762cfadf0092051832fc644b09e6d83e196d375a3ba4d88f46f9f25d60910b5c` produziu XR24 LINEAR 64×64 com readback, glFinish, import async CREATED, uma apresentação confirmada por `wp_presentation` (refresh 16.665.555ns, flags0x7) e release do wl_buffer. O foco, DSI apagada, Virtual-1, master do Umbriel e os recursos anteriores foram preservados, zero faults. Uma apresentação não é benchmark nem prova de fence implícita.

Com o gate anterior, o KWin candidato foi iniciado por 100,312s na DSI, ainda nested (não DRM direto), com a pilha EGL/GBM Panfrost em RO, `KWIN_RENDER_NODES=/dev/dri/card0`, sem a rota llvmpipe forçada, `KWIN_DISABLE_VULKAN=1`, overlays desligados e `PAN_MESA_DEBUG=sync`. Qt Quick permaneceu software nessa etapa para isolar o compositor. O próprio `org.kde.KWin supportInformation` informou `Mali-G720 MC7 (Panfrost)`, GLES3.1, Mesa26.3.0-devel git-2f7cea2a59, GPU class Mali Gxx. Os FDs/card0 não master, mali0/dma_heap/system, mapas da Mesa-kbase e SHA dos binários confirmaram a rota. Serviço/guard RC0, zero faults e rollback/cafeína PASS. **O usuário observou melhoria forte e sumiço dos artefatos**. Isso constitui aceite humano desses movimentos na configuração diagnóstica; FPS, regularidade prolongada, app Android/Linux e fence assíncrona seguem distintos.

<img src="../visual-qa/plasma-native-20261231/dsi-kbase-panfrost-home.png" width="300" alt="Plasma Mobile compositado por hardware Mali no Rodin"/>

[Recibo de apresentação, renderer, captura e rollback](../visual-qa/plasma-native-20261231/kwin-kbase-native-dsi-sync.json). Próximo gate: Qt Quick em OpenGL, aplicativos com perfis de teste e validação de sincronização sem debug, preservando o kernel/driver/Mesa global.

### Qt Quick GPU e correção da ativação dos aplicativos

Na sessão separada com KWin Mali e **Qt Quick OpenGL**, `plasmashell` apresentou `QSG_RHI_BACKEND=opengl`, ausência de `QT_QUICK_BACKEND=software`, Mesa-kbase libgallium mapeada e FD próprio de `/dev/mali0`. DSI e KWin hardware continuaram confirmados, 141,814s, unit/guard RC0, zero novos faults e rollback. Não há benchmark de FPS. O usuário havia observado melhoria forte/sumiço dos artefatos no teste do KWin hardware anterior.

A janela Telegram sumia porque a instância D-Bus ativada **não tinha sessão Wayland**: processo vivo, `QT_QPA_PLATFORM=offscreen`, sem WAYLAND_DISPLAY, mapeou libqoffscreen e reportou QRhiGles2/OpenGLWidget falhando; não era crash de GPU. O daemon privado iniciava antes do compositor, com ambiente provisório para o envmanager. Atualizei o ambiente de ativação exclusivamente no barramento privado, após verificar o listener do KWin; encerrei apenas a própria instância offscreen e relancei. Agora processo em Wayland (libqwayland), janela maximizada **Welcome to Telegram Desktop / Start Messaging**. Sem entrar em conta. O [helper restrito](../tools/plasma-private-activation-env.sh) fixa essa etapa do launcher; teste negativo rejeita barramento global.

<img src="../visual-qa/plasma-native-20261231/dsi-telegram-wayland-welcome.png" width="300" alt="Telegram Desktop real após correção Wayland"/>

Firefox: janela e teclado visíveis, DNS do Google resolveu pela rede normal do dispositivo (sem alteração de rede; namespace de apps de teste apenas compartilha rede e cópia RO de DNS). O onboarding inicial não mostrou Google. Mensagem de canal encerrado após o stop controlado não comprova crash. VLC instalado, mas módulo Qt da interface não inicializou; a primeira rodada não provou vídeo. Próxima prova específica: perfil Firefox pré-configurado sem onboarding e URL explícita, VLC vout GLES2 com interface dummy, decoder software e clipe sintético mudo (640×360, 30fps, 8s). Nenhum desses resultados é prova de áudio ou hardware decode. [Recibo de QtQuick, Telegram e apps parciais](../visual-qa/plasma-native-20261231/kwin-kbase-qtquick-telegram-repair.json).

### Recents corrigido e auditoria de efeitos

O bug dos aplicativos recentes não era falta de janelas: o TasksModel real encontrou três linhas IsWindow=true/skipTaskbar=false, e ActivityManager/KGlobalAccel estavam presentes. O KWin identifica suporte de animações pelo EGLDisplay do dispositivo primário ([fonte KWin](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/scene/workspacescene.cpp#L861-L864)); o dispositivo híbrido kbase pode ter classificação EGL diferente do renderer real Mali já comprovado. O opt-in de diagnóstico `KWIN_EFFECTS_FORCE_ANIMATIONS=1` só no processo privado, `AnimationDurationFactor=0.65` e atalhos privados permitiram uma auditoria útil, mantendo efeitos extras explicitamente desabilitados. **55/55 lógico reportado suportado não significa 55/55 testado.** No primeiro diagnóstico 24 loaded, único explicitamente habilitado faltante: mobiletaskswitcher. O loader tentou carregar e rejeitou o QML em TaskList.qml:129:33 ("Type annotations on default parameters are not supported"). O mesmo erro foi reproduzido por `qmlcachegen --only-bytecode` no PC. O [patch mínimo](../patches/plasma-mobile/0002-recents-qt-default-argument-compat.patch) remove somente int/void na função setTaskOffsetValue, preservando defaults e corpo; bytecode RC0. Os outros helpers foram testados e não exigiram mudanças.

No Rodin, bind RO do TaskList corrigido sem override ActionDrawer/qmldir: mobiletaskswitcher loaded, botão Recentes do filho gera efeito ativo, screenshot mostra cartões Settings+Calculator e Close All. Foi toque sintético controlado no socket próprio, não uma alegação de validação do gesto físico global. O [recibo](../visual-qa/plasma-native-20261231/kwin-recents-apps-correction.json) inclui SHAs, inventário e prova do app.

<img src="../visual-qa/plasma-native-20261231/dsi-recents-mobile-effect.png" width="310" alt="Recents corrigido com cartões de dois apps reais"/>

#### Efeitos: 55 conhecidos, 55 suportados no perfil corrigido, 25 carregados

A tabela é inventário, não execução de cada efeito. "Opcional" significa sem pedido/override de habilitação nesse perfil; não é erro por não estar carregado. Nenhum dos 30 não carregados está explicitamente habilitado no perfil. O único requisito mobile antes ausente era `mobiletaskswitcher`, agora comprovado acima. Não habilitar tudo para inflar completude.

| Efeito | Suportado | Carregado | Configuração/classificação |
|---|---|---|---|
| `dialogparent` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `dimscreen` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `eyeonscreen` | Sim | Não | Opcional/transição; não selecionado no perfil |
| `fade` | Sim | Não | Opcional/transição; não selecionado no perfil |
| `fadedesktop` | Sim | Não | Desabilitado explicitamente na configuração privada/mobile |
| `fadingpopups` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `frozenapp` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `fullscreen` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `login` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `logout` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `maximize` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `mobiletaskswitcher` | Sim | Sim | Requisito mobile, corrigido/PASS Recents |
| `scale` | Sim | Não | Desabilitado explicitamente na configuração privada/mobile |
| `sessionquit` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `squash` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `translucency` | Sim | Não | Desabilitado explicitamente na configuração privada/mobile |
| `windowaperture` | Sim | Não | Desabilitado explicitamente na configuração privada/mobile |
| `blendchanges` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `blur` | Sim | Não | Desabilitado explicitamente na configuração privada/mobile |
| `colorblindnesscorrection` | Sim | Não | Opcional de acessibilidade/visualização |
| `colorpicker` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `diminactive` | Sim | Não | Opcional de acessibilidade/visualização |
| `dwellclicker` | Sim | Não | Opcional de acessibilidade/visualização |
| `fallapart` | Sim | Não | Opcional/transição; não selecionado no perfil |
| `glide` | Sim | Não | Opcional/transição; não selecionado no perfil |
| `hidecursor` | Sim | Não | Opcional de acessibilidade/visualização |
| `highlightwindow` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `invert` | Sim | Não | Opcional de acessibilidade/visualização |
| `kscreen` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `magiclamp` | Sim | Não | Opcional/transição; não selecionado no perfil |
| `magnifier` | Sim | Não | Opcional de acessibilidade/visualização |
| `mouseclick` | Sim | Não | Opcional de diagnóstico |
| `mousemark` | Sim | Não | Opcional de acessibilidade/visualização |
| `outputlocator` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `overview` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `screenedge` | Sim | Não | Desabilitado explicitamente na configuração privada/mobile |
| `screentransform` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `shakecursor` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `sheet` | Sim | Não | Opcional/transição; não selecionado no perfil |
| `showcompositing` | Sim | Não | Opcional de diagnóstico |
| `showfps` | Sim | Não | Opcional de diagnóstico |
| `showpaint` | Sim | Não | Opcional de diagnóstico |
| `slide` | Sim | Não | Desabilitado explicitamente na configuração privada/mobile |
| `slideback` | Sim | Não | Opcional/transição; não selecionado no perfil |
| `slidingnotifications` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `slidingpopups` | Sim | Não | Desabilitado explicitamente na configuração privada/mobile |
| `startupfeedback` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `systembell` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `thumbnailaside` | Sim | Não | Opcional/transição; não selecionado no perfil |
| `tileseditor` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `touchpoints` | Sim | Não | Opcional de acessibilidade/visualização |
| `trackmouse` | Sim | Não | Opcional de acessibilidade/visualização |
| `windowview` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |
| `wobblywindows` | Sim | Não | Desabilitado explicitamente na configuração privada/mobile |
| `zoom` | Sim | Sim | Carregado por defaults; funcionalidade individual não testada |

Serviços do bus privado naquele ensaio:

| Serviço | Owner | Interpretação |
|---|---|---|
| `org.kde.KWin` | Sim | Presente; capacidade individual ainda exige teste |
| `org.kde.plasmashell` | Sim | Presente; capacidade individual ainda exige teste |
| `org.kde.ActivityManager` | Sim | Presente; capacidade individual ainda exige teste |
| `org.kde.kglobalaccel` | Sim | Presente; capacidade individual ainda exige teste |
| `org.kde.StatusNotifierWatcher` | Não | Ausente: bandeja/StatusNotifier ainda não integrada |
| `org.freedesktop.Notifications` | Sim | Presente; capacidade individual ainda exige teste |
| `org.freedesktop.portal.Desktop` | Sim | Presente; capacidade individual ainda exige teste |
| `org.kde.Solid.PowerManagement` | Não | Ausente no sandbox: energia do sistema não deve ser inferida |

O efeito Recents passou com módulos QML reais do pacote, sem recompilar o driver. A sobreposição anterior de ActionDrawer/QML filesystem revelou warnings de enum/tipos no log stderr (e ícones recolhidos ausentes). **Não promover aquela técnica como solução final.** Usar preset nativo, densidade apropriada e/ou compilar o componente Plasma Mobile com patch em fonte (mantendo registro qrc).

Firefox/Google público também passou em ensaio separado com Qt Quick GPU: screenshot de www.google.com em português, sem conta, teclado visível, DNS OK e rede normal do Rodin. <img src="../visual-qa/plasma-native-20261231/dsi-firefox-google-public.png" width="290" alt="Firefox Google público real no Plasma do Rodin"/>

VLC 3.0.24-8: plugin Qt6 instalado, interface Qt não inicializou; tentativa específica dummy/GLES2 com clip sintético mudo chega ao decoder mas falha na abertura de janela (`parent window not available`) e depois em get_buffer. O [código oficial VLC3](https://github.com/videolan/vlc/blob/3.0.24/modules/video_output/wayland/xdg-shell.c#L192-L206) liga o protocolo legado xdg_shell, enquanto o compositor filho anuncia xdg_wm_base estável v6. Portanto não alegar falha de codec ou GPU; falta caminho de janela compatível (VLC4 ou adaptação do window provider, investigação Qt interface), sem voltar para X11. Áudio/hardware decode seguem não provados.

### Densidade física, recorte da câmera e RAM (Rodin, 31/12)

O preset nativo [`xiaomi,rodin.conf`](../configs/plasma-mobile-device-presets/xiaomi,rodin.conf) replica medidas físicas da configuração Android que corresponde ao painel 1220×2712, sem copiar a densidade de outro painel. O envmanager confirmou a seleção e gerou `[Panels][WhenOnTop]` com altura102, paddings56 e centro78. Teste real com KWin GLES Mali e QtQuick OpenGL, sem reativar a sobreposição de ActionDrawer: escala aplicada em DSI-1 pelo pai, leitura de QML no filho e capturas do framebuffer do workspace filho. Virtual-1 preservado; **não é compositor direto DRM/KMS**.

| Escala real | Viewport QML | DPR inteiro Qt | Resultado Quick Settings |
|---|---|---|---|
| 2,5 | 488×1084 | 3 | 4 colunas, modo retrato |
| 3,0 | 406×904 | 3 | 3 colunas, painel legível |
| 3,125 (~500 dpi Android) | 390×867 | 4 | 3 colunas, duas páginas, aproximação mais fiel da densidade Android |

<img src="../visual-qa/plasma-native-20261231/dsi-density-25-shade.png" width="220" alt="Rodin real escala 2.5 Quick Settings"/> <img src="../visual-qa/plasma-native-20261231/dsi-density-30-shade.png" width="220" alt="Rodin real escala 3.0 Quick Settings"/> <img src="../visual-qa/plasma-native-20261231/dsi-density-3125-shade.png" width="220" alt="Rodin real escala 3.125 Quick Settings"/>

**UX FAIL: barra de status muito baixa.** O usuário confirmou fisicamente que relógio/rede não alinham ao recorte da câmera. Na captura a 3,125, relógio está centrado aproximadamente em y=52 (px lógicos); o centro esperado para altura física 102 é ~16.3 lógicos. [`PanelSettingsDBusObjectManager`](https://invent.kde.org/plasma/plasma-mobile/-/blob/v6.8.4/components/mobileshellstate/panelsettingsdbusobjectmanager.cpp) divide valores por `KScreen::Output::scale()`, e o [StatusBar](https://invent.kde.org/plasma/plasma-mobile/-/blob/v6.8.4/components/mobileshell/qml/statusbar/StatusBar.qml) usa `defaultTopPanelHeight` para a linha, e centraliza conteúdo. A geometria observada é consistente com escala KScreen 1 ou valor desatualizado, mas falta ler diretamente a propriedade do barramento privado. O `statusBarCenterSpacing` é exposto pelo serviço, mas não consumido por esse StatusBar. Não alegar safe-area final; ainda falta medir o `Panels` DBus, corrigir a divisão no perfil nested, bloquear centro conforme recorte, provar orientação e teclado. DPR arredondado Qt não é o fator físico.

<img src="../visual-qa/plasma-native-20261231/dsi-density-3125-home.png" width="260" alt="Rodin real densidade 3.125 demonstrando barra baixa"/>

`ActionDrawer.qml:101` stock QRC emite `Cannot read property 'Portrait'/'Landscape' of undefined`; visual abre com densidade estreita, a referência enum ainda precisa correção upstream/compilação de fonte, não esconder erro. Indicador de rede e bateria na sessão sem serviço real não refletem hardware: não contar 0% como leitura válida. NetworkManager no Rodin, verificado de modo passivo depois do ensaio, está `State=70`, `Connectivity=4`, `wlan0` Wi-Fi conectado; USB Ethernet fora da gestão NM. Não confundir isso com o indicador sandbox.

RAM em captura de sessão já iniciada, sem browsers/emuladores: cgroup atual 540 MiB (pico566 MiB); PSS somado ~534 MiB, plasmashell297 MiB, KWin98 MiB, teclado63 MiB, ActivityManager15 MiB. Umbriel pai excluído; cache de arquivo já contém shmem (não somar novamente). Não equivale ao consumo de um boot independente. Térmica pico SoC63,266°C e bateria36,8°C; zero faults de GPU, RC0, rollback validado (DSI scale1,5/DPMS anterior, foco e Virtual-1 preservados, sem janela filha, cafeína removida). [Recibo completo com hashes e leituras](../visual-qa/plasma-native-20261231/plasma-rodin-density-preset.json).

### Correção de alinhamento e rede real (seguimento no Rodin)

**PASS visual e humano nesta sessão privada.** KScreen do KWin nested medido, não inferido: WL-0, `scale=1`, tamanho do modo 1219×2709, rotação normal, enquanto a saída-pai DSI-1 usa escala3,125 (viewport390×867). O serviço de painel interpreta as dimensões do preset pelo KScreen; sem adaptação, 102 pixels físicos viravam 102 lógicos e o relógio aparecia em y≈52. O novo preset **exclusivo do perfil nested testado** converte as medidas físicas por `kscreen_scale / parent_scale`: altura32,64; side padding17,92; centro24,96. O D-Bus do Plasma confirmou os valores antes e depois do Quick Settings. A imagem real mostra relógio em y≈17 e o usuário confirmou o alinhamento junto da câmera. O preset físico original permanece 102/56/78; não instalar o valor convertido globalmente. [`plasma-device-preset-normalize.py`](../tools/plasma-device-preset-normalize.py) produz a versão privada a partir das escalas medidas e evita dupla normalização quando elas coincidem. Em sessão direta escala discordante é erro a diagnosticar, não corrigir na marra. Ainda não provada exclusão rígida na faixa central com todos os ícones, pois upstream StatusBar não consome centerSpacing; nem orientação/teclado em todos os perfis.

<table><tr><th>Antes: y≈52, rede não integrada</th><th>Depois: y≈17, Wi-Fi real</th></tr><tr><td><img src="../visual-qa/plasma-native-20261231/dsi-density-3125-statusbar-before.png" width="390" alt="Recorte do status anterior real"/></td><td><img src="../visual-qa/plasma-native-20261231/dsi-density-3125-statusbar-nm-corrected.png" width="390" alt="Recorte do status corrigido real"/></td></tr></table>

Capturas originais reais, recortadas somente para comparar a barra sem divulgar nomes de rede (nenhum pixel sintetizado). O indicador mudou de rede indisponível para Wi-Fi real, com NetworkManager `State=70 / Connectivity=4`, dispositivo WLAN `State=100`, AP ativo e qualidade70 na mesma sessão. Os valores não são mocks; não houve mudança de rota, perfil, Wi-Fi, rádio ou driver. A navegação Firefox Google já tinha sido provada em ensaio anterior, sem repetir desnecessariamente.

**Integração mínima segura:** `xdg-dbus-proxy` ARM64 0.1.9-1, pacote `e757b530b6a388c94c4b1e249c9a57e2914a25dc08e3196fa0404aa73e278cdf` SHA256 no índice de pacotes ALARM, assinatura oficial válida (Arch Linux ARM Build System) e binário SHA256 `03881440c8ba43700cb449330e4b9737b2d89e5ebc514c96281230dc8a4b8ffb`. Processo fora do bwrap mas executado com UID do usuário normal, socket curto temporário e único, bind apenas desse socket e `DBUS_SYSTEM_BUS_ADDRESS` privado. Nenhum bus host inteiro é montado. O [launcher de proxy](../tools/plasma-nm-readonly-proxy.sh) concede somente leituras específicas NM de estado, objetos de dispositivos/ativos/APs e sinais necessários; **nega** Set, ActivateConnection, Disconnect, RequestScan, GetSecrets, outros serviços e conteúdo de perfis não ativos. GetSettings é permitido só para caminho exato do perfil ativo na inicialização: a [especificação do D-Bus](https://invent.kde.org/frameworks/networkmanager-qt/-/blob/v6.33.0/src/dbus/introspection/org.freedesktop.NetworkManager.Settings.Connection.xml#L52-60) afirma explicitamente que não contém segredos. Não publicar nome de perfil/SSID/endereços. A [fixture adversarial](../tests/plasma-nm-readonly-proxy.py) executa bus descartável local; cinco leituras e seis negações + serviço não relacionado negado, nenhum método proibido chegou à fixture. O [normalizador](../tests/plasma-device-preset-normalize.py) validou os três fatores medidos, no-op com escalas iguais, grupo/orientação preservado e recusas de escala inválida e discrepância em sessão direta.

Duas tentativas falharam antes da correção: socket Unix com path maior que o limite; corrigido com socket curto. Uma política inicialmente restrita demais deixou `Settings.Connections`/GetSettings indisponíveis: o KWin GPU e as leituras do NM funcionaram mas o plasmashell caiu. A fonte upstream explica a falha provável: [`ActiveConnectionPrivate::propertyChanged`](https://invent.kde.org/frameworks/networkmanager-qt/-/blob/v6.33.0/src/activeconnection.cpp#L262-267) e [`WirelessStatus::stateChanged`](https://invent.kde.org/plasma/plasma-nm/-/blob/v6.8.4/libs/wirelessstatus.cpp#L45-58) desreferenciam conexão/configuração sem validar null. Com leitura do perfil ativo exato (um perfil) e sem GetSecrets, shell estável e Wi-Fi renderizado. Não liberar conteúdo de todos os perfis. Para mudar conexão/possíveis perfis novos, ainda é necessário lidar com null upstream e política dinâmica validada; esta sessão é status-only, não gerenciador de rede completo.

**Redes disponíveis:** consulta real de cache sem rescan mostrou exatamente **1 AP** nos três mecanismos host NM (`AccessPoints`, `GetAccessPoints`, `GetAllAccessPoints`) e os mesmos três via proxy; `Strength` legível dos dois lados. `nmcli dev wifi list --rescan no` trouxe uma entrada; `wpa_cli scan_results` também uma; LastScan presente. Usuário observou ausência de outras redes disponíveis. A ponte não filtra APs descobertos: o cache do backend só tinha um. Não foi disparado scan ativo nem mudado driver; investigação/scan coordenado com agentes de driver permanece pendente. Não confundir lista de conexões salvas com APs detectados e não alegar Wi-Fi completo por causa do ícone correto.

[Recibo consolidado da barra e ponte NM, com SHA, estados e rollback](../visual-qa/plasma-native-20261231/plasma-rodin-nm-safearea.json). Ensaio final GPU fault 0, reinicializações do plasmashell 0, rollback PASS e sem processos/socket de proxy residual.

### Checkpoint offline replicável e candidato QRC do ActionDrawer

O [perfil congelado](../configs/plasma-rodin-profile/README.md) contém pinos, artefatos/versões, fragments, preset físico e normalizador, KWin/Mali/Qt Quick diagnóstico, Recents, ativação D-Bus, proxy NM status-only e exemplo de unit manual desabilitado. O assembler recompõe o TaskList exato e verifica os binários, sem instalar, montar ou consultar aparelho; diretório local preparado com runtime EROFS compartilhado por hardlink (zero duplicação dos 381071360 bytes), KWin e proxy precompilados, 24 arquivos de perfil verificados. Base ARM `/usr` também passou nos pinos; não alterar Mesa global, autostart ou driver. O novo launcher genérico é preparação offline, não um resultado físico. A validação anterior do software físico permanece nos recibos acima; preservar o supervisor original/lease.

ActionDrawer: wrapper QML no filesystem não corrige QRC (`qmldir` tem `prefer :/org/kde/plasma/private/mobileshell/`). A [fonte 6.8.4](https://invent.kde.org/plasma/plasma-mobile/-/tree/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0) usa `MobileShell.ActionDrawer.Portrait/Landscape` ao importar seu próprio módulo; foi o erro real registrado. [Patch 0003](../patches/plasma-mobile/0003-actiondrawer-self-enum-compat.patch) preserva enum público 0/1, propriedade `mode` gravável e breakpoint `gridUnit*35`; filhos (19 referências) leem `portraitModeActive` da instância. Não força retrato nem muda layout dock/landscape. Qt6.12.1 cachegen bytecode três QML PASS, teste Qt Quick de orientação (7 casos + override) 10/10. CI [52900380417](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/52900380417) SUCCESS apenas target `mobileshellplugin`, módulo ELF AArch64, artefato18303806665 ZIP SHA `543a91756dfcc83a14a2c309f4a8a374dce47af777efb0706b44755e79c84b35`, tar SHA `4af95de5110b3d6bea660efb048edfd2275776f52db7677de36451b8558addd4`. Descarga preservada antes de expirar, todos os hashes internos conferidos.

[ABI exata](../visual-qa/plasma-native-20261231/plasma-actiondrawer-qrc-abi.json) PASS: 39 DT_NEEDED idênticos, RUNPATH/SONAME equivalentes, 134 dependências da base, 480 imports fortes/versionados resolvidos e quatro exports da base retidos. O plugin real mudou SHA `147eafb5d1ae37dfef3b07f7a5252f43ad2afe61625559e283fb3462051e026f` → `d422bfc576da12e0d4788ce6ec31d7d9b53cbdae77b642daa9ab04a6568bfa8c`, três QML alterados, `qmldir`/privilege intactos. Artefato parcial tem 93 arquivos da parte compilada, sem 50 arquivos de subplugins independentes: **usar bind RO dos quatro arquivos alterados, nunca substituir diretório inteiro**. Gate de ABI e markers QRC não prova execução. Nenhum binário foi implantado; próximo operador deve validar import QRC, estado retrato/paisagem/docked e ausência do TypeError, sem repetir CI ou alterar drivers. VLC posterior foi testado separadamente pelo worker na [branch de correção Wayland](https://github.com/Deivisan/rodin-mobile-shell/blob/9e045f50a2e7846144fc6640f3eb5f64324c050e/docs/vlc3-stable-wayland-rodin-20261231.md), vídeo software/mudo; Qt GUI/decodificação hardware seguem pendentes e não incorporados automaticamente ao perfil base.
