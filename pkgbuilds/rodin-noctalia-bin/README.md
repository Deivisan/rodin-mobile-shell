# rodin-noctalia-bin

Noctalia v5.8.0 + noctalia-greeter v1.7.3 + luciole v1.3.0, binarios aarch64 do
release `v0.1.0-rodin-pinned-20261225` de `Deivisan/rodin-mobile-shell`
(SHA256 `2c25f4b59360da55337022da2baab1680f58cc574672f519889bed590406b04f`).

## Dependencias

Baseadas no `NEEDED.txt` do artefato e no `readelf -d` por binario.
Nenhum `depends` cita `mesa`, `llvm-libs` ou `libglvnd` oficial:
EGL/GLES vem de `rodin-libglvnd`, e o GBM/vendor vem de `mesa-kbase-provider`.

`noctalia` e `luciole` exigem `GLIBC_2.43`; por isso `glibc>=2.43`.

PAM do lockscreen: servico `login` (padrao `meson -Dpam_service=login`,
string `login` presente em `/usr/lib/noctalia/noctalia-pam-helper`).
Nao e necessario arquivo PAM proprio.

## Config mobile

Instalada como referencia em
`/usr/share/rodin-mobile/noctalia/config.mobile.toml`.
Copiar manualmente para `~/.config/noctalia/config.toml` do usuario da sessao.
O pacote nao escreve em home de usuario.

## Brilho: `/sys/class/leds/lcd-backlight`

No rodin o brilho e o LED `/sys/class/leds/lcd-backlight` (max 16383), nao
`/sys/class/backlight`. O Noctalia v5.8.0 procura backlight em
`/sys/class/backlight` e usa o logind com subsistema `"backlight"`.

O pacote instala `/usr/lib/udev/rules.d/90-rodin-lcd-backlight.rules`, que da
escrita ao grupo `video` no atributo `brightness`. Isso **nao** faz o
Noctalia encontrar o LED. Alternativas a medir depois:

- symlink ou dispositivo `backlight` falso apontando para o LED (nao incluido);
- patch/shim no Noctalia;
- controle externo de brilho.

A regra usa `RUN+=` com `chgrp`/`chmod`, que o udev aceita mas e desencorajado;
revisar se o atributo ja tem grupo adequado no aparelho (nao verificado).

## media-island

A config mobile usa o widget `notoxus/media-island:now-playing`. O plugin nao
esta no tarball. `noctalia config validate` passou no CI com 2 avisos por isso.
Sem o plugin, o widget central da barra fica ausente. Empacotar o plugin ou
trocar por um `[[layer]]` proprio fica pendente.
