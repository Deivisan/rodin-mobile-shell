# rodin-mobile-shell

Shells e compositores Wayland mobile compilados para **aarch64 (Arch Linux ARM)**, com alvo no **POCO X7 Pro** (`rodin`). Foco principal: **Umbriel + Noctalia Mobile**; Phosh, Plasma Mobile e GNOME Mobile são compilados como alternativas e referência.

> Experimental. Nada aqui foi validado em scanout no aparelho; build verde só prova que compila.

**Adaptando uma interface?** Comece pelo [contrato de capacidades do Rodin](docs/adaptacao-hardware-rodin.md): o que exibir, o que ocultar e como distinguir prova no aparelho de suporte apenas no Android.

## Hardware-alvo
MT6899 · Mali-G720 MC7 (`mali_kbase`) · `DSI-1` 1220×2712 · sem `renderD*` e sem VT · mesa-kbase (GLES2 + GBM, PanVK).

## Workflows
| Stack | Status | Pinned |
|---|---|---|
| Umbriel | [![build-umbriel](https://github.com/Deivisan/rodin-mobile-shell/actions/workflows/build-umbriel.yml/badge.svg)](https://github.com/Deivisan/rodin-mobile-shell/actions/workflows/build-umbriel.yml) | v1.1.0 |
| Noctalia (+ greeter, luciole) | [![build-noctalia](https://github.com/Deivisan/rodin-mobile-shell/actions/workflows/build-noctalia.yml/badge.svg)](https://github.com/Deivisan/rodin-mobile-shell/actions/workflows/build-noctalia.yml) | v5.8.0 |
| Phosh / Phoc / Stevia | [![build-phosh-stack](https://github.com/Deivisan/rodin-mobile-shell/actions/workflows/build-phosh-stack.yml/badge.svg)](https://github.com/Deivisan/rodin-mobile-shell/actions/workflows/build-phosh-stack.yml) | v0.59.0 |
| Plasma Mobile | [![build-plasma-mobile](https://github.com/Deivisan/rodin-mobile-shell/actions/workflows/build-plasma-mobile.yml/badge.svg)](https://github.com/Deivisan/rodin-mobile-shell/actions/workflows/build-plasma-mobile.yml) | v6.8.4 |
| GNOME Mobile | [![build-gnome-mobile](https://github.com/Deivisan/rodin-mobile-shell/actions/workflows/build-gnome-mobile.yml/badge.svg)](https://github.com/Deivisan/rodin-mobile-shell/actions/workflows/build-gnome-mobile.yml) | commits de `mobile-51` |

Agendamento semanal (um por dia, seg–sex) em `mode=latest`.

## Disparar
```sh
gh workflow run build-umbriel.yml -R Deivisan/rodin-mobile-shell                      # pinned
gh workflow run build-umbriel.yml -R Deivisan/rodin-mobile-shell -f mode=latest
gh workflow run build-umbriel.yml -R Deivisan/rodin-mobile-shell -f custom_ref=main
# os cinco em paralelo
for w in umbriel noctalia phosh-stack plasma-mobile gnome-mobile; do
  gh workflow run build-$w.yml -R Deivisan/rodin-mobile-shell
done
```

## Baixar artefatos
```sh
gh run list -R Deivisan/rodin-mobile-shell
gh run download <run-id> -R Deivisan/rodin-mobile-shell -D artifacts/
```
O `tar.zst` é a árvore `/usr/…` instalada. **Não extraia por cima do sistema** antes de ler [as notas de libglvnd/mesa-kbase](packaging/notes-libglvnd-mesa-kbase.md).

## Estrutura
| Caminho | Conteúdo |
|---|---|
| `.github/workflows/` | 5 builds aarch64 |
| `packaging/` | versões, resolução de refs, scripts de build, notas |
| `configs/` | configs mobile de Umbriel, Noctalia, greetd, sessão e systemd |
| `docs/` | arquitetura, medições, matriz |
| `research/` | acompanhamento de upstreams |
| `patches/noctalia/` | patch de brilho por LED `lcd-backlight` (aplicado no build do Noctalia) |
| `plugins/noctalia/` | `dynamic-island` (`rodin/dynamic-island`) e `media-island` (`notoxus/media-island` 1.0.2, opcional) |
| `udev/` | regra para o grupo `video` escrever no LED `lcd-backlight` |
| `visual-qa/` | auditoria geométrica 1220×2712 (`check_layout_1220x2712.py`, aceita `--umbriel-config/--noctalia-config`) |
| `pkgbuilds/` | PKGBUILDs ALARM aarch64 sem `mesa`/`llvm-libs` stock (verificados por `verify-pkgbuilds.yml`) |

Versões upstream agora: `packaging/resolve-upstream-refs.sh --all`.
