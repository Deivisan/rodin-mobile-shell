# VLC no KWin nativo do Rodin: janela estável e encerramento corrigidos

31/12/2026 UTC, Arch ARM nativo (.166), VLC 3.0.24-8, KWin 6.8.4 da bancada Plasma Mobile, **saída virtual Virtual-0** 640×480 no próprio POCO X7 Pro. Sem QEMU, X11, mudança na Mesa global, driver ou tela física.

| Gate | Resultado |
|---|---|
| VLC3 + xdg_wm_base estável do KWin (v6 anunciado, vincula v1) | ✅ PASS nativo |
| Demux MP4, avcodec H264, saída SHM por software | ✅ PASS nativo |
| Clipe mudo, fim da playlist e saída limpa | ✅ PASS nativo (RC0, 221 attach de wl_buffer não nulo, 220 releases observados) |
| Rebuild ARM64, link estrito, ABI VLC3 | ✅ PASS, os dois plugins recompilaram byte-idênticos |
| Propriedade de buffer em debug/release | ✅ 6 cenários × 2 perfis, fixture local sem GUI |
| Interface Qt, tela física DSI, gestos, áudio, decode hardware e GLES2 | Não demonstrados |

## Evidência do vídeo

| 00:00.933 (índice da fonte = 28) | 00:02.500 (índice da fonte = 75) |
|:---:|:---:|
| <img src="../visual-qa/vlc-native-20261231/final-frame1.png" width="360" alt="VLC real no KWin virtual, primeiro timestamp"> | <img src="../visual-qa/vlc-native-20261231/final-frame2.png" width="360" alt="VLC real no KWin virtual, segundo timestamp"> |

São duas capturas reais da saída virtual ScreenShot2 do KWin, com 53.322 pixels RGB diferentes. Os números impressos pelo vídeo são timestamps e índices da fonte, **não FPS medidos**. O clipe sintético de 8 s, 640×360, H264 30 fps sem áudio é [o mesmo da tentativa anterior](../visual-qa/vlc-native-20261231/rodin-test-video.mp4). SHA256 `8bfd602ed596f84e72547ab11c3b0085a1f75c102b62f0d2bc274e149b8c404d`. Attach/release são contagens do protocolo, não apresentações no painel.

## Diagnóstico e deltas independentes

A [tentativa original](kwin-native-linear-fallback-20261231.md) mostrou VLC3 sem janela. O módulo [xdg-shell.c de VLC 3.0.24](https://github.com/videolan/vlc/blob/6de05adcbaf2e8b85fe86aad4169393098628119/modules/video_output/wayland/xdg-shell.c#L192-L205) liga `xdg_shell`, protocolo instável v5. KWin anuncia `xdg_wm_base` estável, portanto essa falha não demonstra problema na Mali nem no codec.

1. [Provider estável VLC3](../patches/vlc/0001-vlc3-stable-xdg-wm-base-provider.patch): preserva a ABI `vout window`, vincula xdg_wm_base v1 e xdg_toplevel; cria o papel e título, faz commit sem buffer, espera configuração inicial e envia ACK antes de devolver a superfície à saída. Usa xdg-decoration v1 quando disponível. `librodin_xdg_stable_plugin.so` é independente. Primeiro ensaio descartado por flag `--window` não suportada no CLI. A seleção ocorre por precedência do plugin adicional. Na tentativa seguinte, o H264 apareceu, mas o encerramento abortou RC134: `free(): double free detected in tcache 2`, na remoção do vout stock `wl_shm`.
2. [Propriedade de buffer SHM em release](../patches/vlc/0002-vlc3-wl-shm-buffer-release-ownership.patch): upstream [shm.c](https://github.com/videolan/vlc/blob/6de05adcbaf2e8b85fe86aad4169393098628119/modules/video_output/wayland/shm.c#L73-L102) só zera `wl_buffer` user_data quando assertions estão ligadas (`#ifndef NDEBUG`). O detach consulta o mesmo ponteiro em release, então pode liberar a picture duas vezes. O novo callback consulta user_data corrente, rejeita eventos nulos/obsoletos e limpa o campo **antes** de `picture_Release`. A [fixture](../tests/vlc-shm-buffer-ownership.py) extrai exatamente o callback corrigido e testa release, duplicata, ponteiro incompatível, detach após release, detach sem release e buffer nunca usado, com/sem NDEBUG. O replay nativo único com `librodin_wl_shm_plugin.so` concluiu a playlist e saiu RC0, sem double-free.

## Build e repetição

Use o [script do provider](../packaging/experimental/vlc/build-stable-provider.sh) e o [script da saída SHM](../packaging/experimental/vlc/build-buffer-provider.sh): ambos exigem fonte original 3.0.24 acima, SDK do pacote Arch Linux ARM libvlc=3.0.24-8 (extração verificada de `usr/include/vlc` e `usr/lib/libvlccore.so.9.0.1`) e libwayland-client.so.0 ARM64. Build leve no PC, GCC cross 16.2.0, wayland-scanner 1.26.0 e XMLs pinados. Sem recompilar VLC4 ou instalar pacote. SHA256 provider `b0f7792462031c39b3384a15087569f7fc5e5c40862baaa170cf5f9a10231f77`; SHM `b14c825b599ff486e97e7592cece22e6615e2b8153d32887c3f3f2cc503b6dd5`.

O [launcher isolado](../packaging/experimental/vlc/run-native-vlc.sh) representa o replay, agora com `RODIN_PLASMA_STAGE` explícito apontando para a imagem EROFS já preparada. Operador autorizado deve reservar lease, usar tmpfs privado `/run/rodin-vlc-qa.XXXXXX` pertencente ao root (0711), colocar os dois módulos no subdiretório plugins, o clipe, o launcher e o [capturador](../packaging/experimental/vlc/capture-native.py), com SHA256SUMS conferido, e executar somente através do [watchdog](../packaging/experimental/vlc/thermal-run.py) e cgroup externo (AllowedCPUs=0-2, CPUQuota=170%, Nice=13, MemoryMax=900M, TasksMax=150, RuntimeMaxSec=60, KillMode=control-group, RODIN_EMU_SUPERVISED=1), em namespace de montagem privada. O launcher monta imagem EROFS existente RO/overlay RO, expõe apenas udmabuf para KWin software. VLC não vê udmabuf, Mali, DRI, input, rede ou áudio.

```sh
vlc --intf dummy --extraintf none --vout rodin_wl_shm \
  --no-audio --aout dummy --no-one-instance --avcodec-hw=none \
  --play-and-exit --no-video-title-show --no-snapshot-preview -vv rodin-test-video.mp4
```

A interface dummy prova o caminho vídeo sem fingir que os controles Qt6 já foram corrigidos. Houve avisos de D-Bus/hotkeys intencionalmente ausentes no sandbox. Eles não impediram o RC0. Pico amostrado do replay: SoC 52,778 °C, bateria 35,9 °C; zero marcadores de falha de kernel no intervalo. Nenhuma avaliação térmica sustentada. A sessão e o tmpfs do ensaio foram encerrados e limpos.

[Recibo JSON](../visual-qa/vlc-native-20261231/receipt.json). Não é implantação padrão. Próximo gate: interface Qt em Wayland; depois DSI, decode hardware e áudio como gates próprios.

## Perfil Qt para o menu Rodin (candidato, não instalação)

O ensaio acima abria VLC com `--intf dummy`; nunca poderia provar botões de reprodução. O [novo perfil](../packaging/experimental/vlc/qt-profile/vlc-rodin) executa o **VLC Qt real** como usuário da sessão Wayland. Pede vídeo em janela separada (`--no-embedded-video`), saída `rodin_wl_shm` e decodificação de referência por CPU; não desativa áudio. A [interface Qt correspondente à fonte](https://github.com/videolan/vlc/blob/6de05adcbaf2e8b85fe86aad4169393098628119/modules/gui/qt/qt.cpp#L760-L792) declina janelas standalone, deixando o provider XDG estável criá-las. São **duas janelas** (controle e vídeo) neste primeiro candidato, não controles sobrepostos ao vídeo. Qt, DSI e áudio ainda não têm recibo neste perfil.

O identificador é `vlc.desktop`, sem duplicar o ícone. O arquivo fica numa camada XDG **exclusiva da sessão Rodin**, não substitui o desktop nem as associações MIME globais de VLC. O menu pode abrir os controles sem arquivo ou passar arquivos **locais** via `%F`; espaços, '%' e nomes que começam com '-' não viram comandos. Streaming não é desativado no player; apenas não é aceito como argumento do lançador de arquivos locais. Não altera Mesa, driver, escala do shell nem os demais aplicativos.

**Preparar na estação com os dois resultados da compilação anterior:**

```sh
python3 packaging/experimental/vlc/qt-profile/stage-profile.py \
  "$SDK_USR" "$XDG_BUILD/librodin_xdg_stable_plugin.so" \
  "$SHM_BUILD/librodin_wl_shm_plugin.so" ./vlc-rodin-pkgroot
```

A pasta de saída deve **não existir**. O script verifica os três SHAs do recibo, copia somente os dois plugins, o lançador e a entrada de menu, e não usa rede nem instala nada. O alvo precisa do VLC/Qt do mesmo conjunto Arch Linux ARM, de Python ≥3.11, plugin QPA Wayland de Qt e de um compositor rodando. O caminho previsto para o plugin GUI de VLC é `/usr/lib/vlc/plugins/gui/libqt_plugin.so`; o lançador relata sua ausência em vez de passar para dummy. Aplique a árvore **apenas** ao staging da sessão Rodin. Nessa sessão, preceda o `XDG_DATA_DIRS` existente por `/usr/share/rodin-mobile` (preservando `/usr/local/share:/usr/share` se vazio); o ID padrão continua compatível com a curadoria. O launcher privado Plasma já admite essa precedência somente quando a camada opcional contém o desktop exato, o wrapper executável, os dois plugins e o core nos pinos existentes. Não prefixa uma camada ausente; se o desktop existe com etapa parcial, link, hash divergente ou outro conteúdo XDG, recusa a sessão diagnóstica. A curadoria KDE resolve o ID uma vez na ordem overlay → stock, incluindo um launcher presente somente na camada Rodin. Folio e MIME do HOME descartável usam a mesma resolução; não escreve em /usr/share/applications ou no MIME global. Para rollback, retire essa camada da sessão e o menu volta à entrada original. O perfil não registra reprodutor padrão nem instala serviços.

**QA da ligação XDG (bancada, sem iniciar Plasma/VLC):** `python3 tests/plasma-vlc-xdg.py` testa o seed privado e o resolvedor GIO reais com entradas controladas (mesmo ID, somente overlay, só stock, sombra invisível/não executável, XDG inesperado). `--exact-usr /caminho/estágio-usr` testa também os dois .so recuperados e o `libvlccore.so.9.0.1` real, nos hashes acima. A rodada passou o overlay exato, 9 adulterações/entradas extras/link/permissão, remoção/rollback, seis casos de descoberta, o teste MIME e o teste Settings existentes. Reconstituir o bundle do perfil com os mesmos artefatos EROFS/KWin (sem rebuild); o assembler passa a carregar os dois arquivos de referência e o novo gate no próprio manifesto. Sem overlay, o valor privado continua `/usr/share`. A entrada de desktop correta não prova lançamento, Qt/QPA ou compatibilidade do compositor/alias Wayland; a prova física continua abaixo.

**Novo gate físico, sem recompilar kernel nem reinstalar o shell:** no boot Arch funcional, abra pelo menu, toque em Abrir, escolha o [clipe do projeto](../visual-qa/vlc-native-20261231/rodin-test-video.mp4), pause e retome pelos controles, alterne entre as duas janelas, feche e reabra. Em DSI real confira dois números de quadro avançando e controles alcançáveis em retrato; diferencie saída física de captura Virtual-0. Esse clipe é mudo: não serve para aprovar áudio. Na sessão isolada conserve o log local (`-vv` de diagnóstico passado diretamente ao binário, não via entrada .desktop), confirme `qt`, `rodin_xdg_stable`, `rodin_wl_shm` e avcodec antes de atribuir o resultado ao perfil. Descrever o primeiro gate que falhou, não publicar dados da biblioteca pessoal. FPS, aceleração hardware e áudio ficam separados.

**Verificação local da entrega:** `python3 packaging/experimental/vlc/qt-profile/test-profile.py -v`. Dez testes de perfil/argumentos/staging e validação Desktop Entry, com socket e bytes de pacote como fixtures; não abrem VLC. A leitura do clipe pelo FFmpeg da bancada produziu 240 quadros com 240 hashes diferentes: confirma que a mídia de teste se move, não que VLC já desenhou esses quadros no painel. Os plugins alvo reais não são rastreados nesta branch; sem o estágio anterior, o pacote não é considerado produzido.
