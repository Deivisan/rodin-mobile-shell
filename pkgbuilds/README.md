# PKGBUILDs ALARM aarch64 — Umbriel + Noctalia + mesa-kbase

PKGBUILDs para Arch Linux ARM aarch64. A construcao e a transacao pacman sao
verificadas pelo workflow `.github/workflows/verify-pkgbuilds.yml`
(`menci/archlinuxarm:base-devel`, `ubuntu-24.04-arm`). Nada e instalado no rodin-arch.

| Diretorio | Pacote | Funcao |
|---|---|---|
| `rodin-libglvnd/` | `rodin-libglvnd 1.7.1-1` | libglvnd oficial reempacotado sem `depends` em `mesa`/`opengl-driver` |
| `mesa-kbase-provider/` | `mesa-kbase-provider 26.3.0-1` | fornece `mesa`, `opengl-driver`, `vulkan-driver`, `libgbm.so=1-64`; vendor GLVND, ICD PanVK, ldconfig |
| `rodin-umbriel-bin/` | `rodin-umbriel-bin 1.1.0-1` | tarball Umbriel v1.1.0 + config mobile |
| `rodin-noctalia-bin/` | `rodin-noctalia-bin 5.8.0-1` | Noctalia + greeter + luciole + config mobile + regra udev lcd-backlight |
| `rodin-mobile-session/` | `rodin-mobile-session 0.1.0-1` | wrapper, autologin VT-less, session.env, greetd exemplo |
| `VERIFY.md` | — | checklist de validacao em container |

Nenhum binario e versionado: os tarballs vem do release por URL em `source=()`.

Ordem de instalacao em sistema limpo (container):
`rodin-libglvnd`, `mesa-kbase-provider`, `rodin-umbriel-bin`, `rodin-noctalia-bin`, `rodin-mobile-session`.

Fontes remotas (SHA256 conferido em 2026-12-25):

- `rodin-umbriel-bin`: `https://github.com/Deivisan/rodin-mobile-shell/releases/download/v0.1.0-rodin-pinned-20261225/umbriel-aarch64-alarm.tar.zst`
- `rodin-noctalia-bin`: `https://github.com/Deivisan/rodin-mobile-shell/releases/download/v0.1.0-rodin-pinned-20261225/noctalia-aarch64-alarm.tar.zst`
- `rodin-libglvnd`: `http://mirror.archlinuxarm.org/aarch64/extra/libglvnd-1.7.1-1-aarch64.pkg.tar.xz`
  (o espelho so mantem a versao corrente; se o libglvnd do ALARM subir de versao, a URL passa a dar 404
  e o SHA256 deixa de bater, exigindo atualizar o PKGBUILD).

As configs instaladas em `/usr/share/rodin-mobile/` sao copias de `configs/*/config.mobile.toml`
no momento do commit; ao alterar as configs, recopiar e atualizar `sha256sums=()`.
