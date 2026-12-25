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

## Primeira rodada (2026-12-25, ~12:10 UTC-3)

Os cinco workflows foram aceitos e disparados em paralelo, mas nenhum job iniciou: o GitHub recusou por **cobrança/limite de gastos da conta** (Actions em repositório privado consome cota). Nenhum passo de compilação rodou; não há erros de build conhecidos ainda.

Checado fora do CI: todos os pacotes de dependência existem no índice do Arch Linux ARM e as opções Meson usadas existem nas fontes de phoc, stevia, phosh, mutter-mobile e gnome-shell-mobile.
