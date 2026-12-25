# Matriz de builds (alvo aarch64, Arch Linux ARM)

Ambiente: runner `ubuntu-24.04-arm` + container `menci/archlinuxarm:base-devel` (rolling, atualizado com `pacman -Syu` a cada run).

| Workflow | Pinned | `latest` resolve | Deps críticas | Artefato |
|---|---|---|---|---|
| build-umbriel | v1.1.0 | última tag estável | wlroots0.20, libdisplay-info, libei, EGL/GLES2/GBM | `umbriel-aarch64-alarm.tar.zst` |
| build-noctalia | v5.8.0 (greeter v1.7.3, luciole v1.3.0) | última tag estável | sdbus-cpp, libpipewire, wireplumber, libqalculate, md4c | `noctalia-aarch64-alarm.tar.zst` |
| build-phosh-stack | phosh/phoc/stevia v0.59.0 | última tag estável | GTK3, libhandy, gmobile, wlroots embutido no phoc | `phosh-stack-aarch64-alarm.tar.zst` |
| build-plasma-mobile | v6.8.4 | última tag estável | Qt 6.12, KF6 6.33, KWin 6.8 | `plasma-mobile-aarch64-alarm.tar.zst` |
| build-gnome-mobile | commits da branch `mobile-51` | maior branch `mobile-NN` | GLib, GJS, mutter próprio | `gnome-mobile-aarch64-alarm.tar.zst` |

Cada artefato traz `BUILDINFO` (refs e commits), `NEEDED.txt` e `PACKAGES.txt`. Retenção: 7 dias.

O status vivo está na aba Actions (badges no README). Build verde **não** prova funcionamento no aparelho.

## Status da CI (2026-12-25, horários UTC-3)

Os 5 workflows passaram em mode=pinned:

| Workflow | Run | Duração do job | Artefato (zip do run) |
|---|---|---|---|
| build-umbriel | 51805858409 | 3m53s | 2,6 MB |
| build-noctalia (+ greeter, luciole) | 51805862159 | 18m07s | 27,7 MB |
| build-phosh-stack | 51806156200 | 3m21s | 3,2 MB |
| build-plasma-mobile | 51806160299 | 8m31s | 7,1 MB |
| build-gnome-mobile | 51805873702 | 4m03s | 7,2 MB |

Correções aplicadas:
- phoc: -Dwlroots:werror=false (o libinput 1.33 traz um switch que o wlroots embutido não trata).
- plasma-mobile: fonte no espelho oficial github.com/KDE/plasma-mobile (invent.kde.org respondeu 403 aos runners).

Pendências: `noctalia config validate` passa com 2 avisos (plugin notoxus/media-island não carregado). Artefatos expiram em 7 dias. Nada foi testado no aparelho.
