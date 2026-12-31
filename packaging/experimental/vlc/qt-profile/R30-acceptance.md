# R30 VLC Qt: uma sessão, mesmo socket e prova dos módulos

O #93 já preserva o provider estável e o SHM que funcionaram no KWin virtual.
O [R30 #634](https://github.com/Deivisan/arch-linux-rodin/pull/634) mostrou que o
estado DSI off era DPMS/idle do Umbriel e não falha do painel, e provou 120/120
atomic flips de 60 Hz em um ensaio de ~2 s. Não foi VLC, prova óptica, CRC,
codec de hardware ou teste Qt. A leitura de mi_display/disp-DSI causou panic
nesse ensaio: não usar esse caminho para diagnosticar vídeo.

## Correção do lançador, sem recompilar plugins

O profile anterior validava um nome de socket, mas deixava WAYLAND_SOCKET
herdado intacto. Pelo [protocolo de cliente Wayland](https://wayland.freedesktop.org/docs/html/apb.html)
um FD herdado muda o caminho de conexão; a Qt e o provider podem acabar em
outro compositor que não o caminho verificado. Além disso o provider VLC3
lê sua própria opção wl-display.

- A revisão recusa FD herdado, traversal relativo e symlink do socket; verifica
  dono do socket e do diretório, sem transmissão/conexão. Fornece o mesmo
  caminho absoluto ao Qt via WAYLAND_DISPLAY e ao provider via `--wl-display`.
- A opção é registrada no próprio [xdg-shell.c VLC3 pinado](https://github.com/videolan/vlc/blob/6de05adcbaf2e8b85fe86aad4169393098628119/modules/video_output/wayland/xdg-shell.c)
  (SHA256 2c59d9c9263bc55351a5d120f5d8390c9987b802fcfd6c308dfcef66d269678f,
  add_string("wl-display",...), var_InheritString). O patch Rodin mantém essa
  declaração e usa xdg_wm_base estável. A versão [window.c](https://github.com/videolan/vlc/blob/6de05adcbaf2e8b85fe86aad4169393098628119/src/video_output/window.c)
  chama o seletor $window; não introduzimos --window como opção CLI não
  comprovadamente registrada nessa ABI. Confirmar o provider pelo log real.
- Não altera cache/config de usuário, volume, biblioteca, Mesa, codecs,
  desktop entry global ou Qt do sistema. Seleção continua Qt separado do vout,
  H.264 por CPU e rodin_wl_shm, não aceleração por hardware.

## Gate físico único (somente quando operador/lease permitir)

1. Confirmar estado do DSI no compositor corrente, escala/saída, coorte e
   kbase, sem consultar mi_display. DSI desativada por idle não é defeito de
   vídeo. Se não há saída interna ativa, parar e registrar. Não pegar outro
   DRM master, alterar DPMS/idle ou desligar um compositor automaticamente.
2. Usar os dois plugins do build anterior pelos pins de #93, verificar
   libvlccore e o plugin Qt de verdade via stage-profile.py. Se o launcher
   reporta hash ou dependência faltante, ainda não é teste H.264. As cópias dos
   plugins privados continuam faltando nesta nuvem; não simular .so.
3. Abra controles e o MP4 de referência de 4 s do projeto com popup Qt real,
   marque os três pulsos visualmente, pause e retome, feche e reabra. Teste
   saída sonora só numa rota já comprovada e escolhida pelo operador. Use um
   log privado novo da mesma execução (`-vv` no binário exato, com os mesmos
   argumentos da preparação do lançador, não no campo %F do menu). Não guardar
   logs de outros vídeos ou enviar os caminhos pessoais para o relatório.
4. `python3 inspect-run.py <log-novo> visual-qa/vlc-av-pulse/rodin-av-pulse.mp4`
   analisa apenas quatro seletores: interface Qt, stable xdg, rodin_wl_shm e
   avcodec. SHA do MP4 confirma referência H.264/AAC, não que o demux ou o
   decodificador processaram todos os quadros. Módulo ausente, alternativo ou
   ambiguamente múltiplo impede promoção. O relatório mantém imagem física,
   áudio, controles e hardware_decode null: estes exigem observação separada.
5. Só se o MP4 continuar preto com DSI disponível, considerar o marcador Cage
   #125 (outro seat após encerrar o teste, não simultâneo). Não repetir KMS
   atômico aprovado nem inferir que callback/framebuffer seja imagem OLED.

**Resultado offline:** os dez testes existentes e três novos de socket, quatro
do classificador e quatro do MP4 passaram. A contraprova original executada
com fixture de socket aceitou WAYLAND_SOCKET=42 (preservou FD) enquanto o
lançador corrigido recusou. Não abrimos AF_UNIX, VLC, Qt, DRM, imagem física,
áudio ou codec de hardware; nenhuma instalação. Não transformar resultado
do classificador em PASS de reprodução.
