# QA isolado de emulação ARM64

Somente bancada: rootfs ALARM descartável com PPSSPP, RetroArch, mGBA, Snes9x, sway, grim e wayland-utils provenientes de pacotes assinados. Não rodar pacote sobre o sistema ativo; não montar X11, /dev/dri, /dev/input, /dev/snd, D-Bus, socket Wayland ou HOME do host. O capturador usa a extensão screencopy da própria sessão headless.

- Compile `build-canary.sh rodin-gba-bars.gba` com clang/lld e Python; o SHA no recibo identifica a ROM original.
- Em sandbox sem rede, com HOME e XDG_RUNTIME_DIR privados, monte este diretório de teste em `/qa`, a ROM gerada em `/qa/rodin-gba-bars.gba` e uma pasta descartável de saída gravável em `/results`. Execute com usuário não-root: `dbus-run-session -- bash /qa/inside.sh ppsspp retroarch mgba`. Use limite de tempo externo e disponibilidade de CPU previamente medida. Sem credenciais, perfil pessoal, abrir ROM externa ou elevar privilégios.
- `rodin-emulation` é o launcher de um **prefixo separado**, não instala nada. Ele precisa estar em `PREFIX/bin`, com binários/cores/assets assinados em `PREFIX/usr` e configuração/canário em `PREFIX/profile`. `rodin-emulation --check` verifica o carregador e o wrapper kbase do Rodin sem abrir app. Se faltar dependência, coletar erro e revisar; não instalar Mesa global nem copiar `libc` do laboratório.
- A prova gráfica do prefixo nativo e o registro dos atalhos no menu do aparelho continuam pendentes. O arquivo portátil de estágio guarda os `.desktop` originais, não os registra e não substitui atalhos existentes.
