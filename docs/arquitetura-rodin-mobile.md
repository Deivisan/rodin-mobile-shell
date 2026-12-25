# Arquitetura: shells Wayland mobile no rodin

Levantamento de 2026-12-25. **[medido]** = observado em ferramenta/código; **[inferência]** = a validar.

## Hardware-alvo
| Item | Valor |
|---|---|
| Aparelho | POCO X7 Pro (`rodin`), MediaTek MT6899 |
| GPU | Mali-G720 MC7, driver de kernel `mali_kbase` (`/dev/mali0`) |
| Display | `DSI-1` 1220×2712 em `/dev/dri/card0`; sem `renderD*`, sem `/dev/fb*` |
| Console | kernel sem `CONFIG_VT` (não existe ttyN) |
| Touch | Goodix, 10 slots |
| Userspace | Arch Linux ARM, glibc 2.43, GCC 16.1, wlroots 0.20 |

## Estado medido da GPU e do touch
PanVK offscreen: PASS. EGL/GLES2 + GBM offscreen: PASS. **Scanout real ainda não foi testado.** Detalhes em [medicoes-gpu-touch-2026-12-25.md](medicoes-gpu-touch-2026-12-25.md).

## Umbriel
- C++23 sobre **wlroots 0.20** (≥0.20.1, <0.21) com **umbrielfx**, fork interno do SceneFX com **renderer apenas GLES2**: sem Vulkan e sem pixman. `WLR_RENDERER=vulkan` não se aplica. [medido]
- Sem `renderD*` há fallback para o nó primário em `umbrielfx/render/egl.c`. Favorável a `card0` único; não testado com kbase. [medido no código]
- Sessão via libseat (logind ou seatd). [medido]
- Protocolos: layer-shell, virtual-keyboard v1, text-input v3 + input-method v2, ext-session-lock, fractional-scale, output-management, idle-notify/inhibit, screencopy, foreign-toplevel, além de protocolos próprios `umbriel_*`. Não foi encontrado `wlr-output-power-management`: DPMS é por ações `dpms-off/dpms-on`. [medido]
- Touch: entrega `wl_touch` e emula clique para clientes sem suporte. **Sem gestos de touchscreen** (os swipes são de touchpad). [medido]

## Noctalia
- Shell C++ nativo, toolkit próprio (`noctalia-ui`), GLES via EGL, sem Qt/GTK. Barra, dock, launcher, control center, notificações, lock screen, OSD, idle e IPC. [medido]
- Touch: o primeiro contato vira evento de ponteiro; sem gestos multitoque de shell identificados. [medido]
- Fala com o Umbriel por protocolos padrão, protocolos `umbriel_*` e socket `UMBRIEL_SOCKET`.

## Volatilidade
Em 2026-12-25 o Umbriel tinha 85 commits depois da v1.1.0 e o Noctalia 61 depois da v5.8.0, sem congelamento declarado. Por isso o projeto fixa **umbriel v1.1.0 + noctalia v5.8.0**; `mode=latest` no CI mede o que muda a cada tag.

## Lacunas para um telefone
| Lacuna | Candidatos |
|---|---|
| Teclado virtual | Stevia, wvkbd, plugin Noctalia (os três protocolos existem no Umbriel) |
| Gestos de borda | `lisgd` (modelo Sxmo) ou patch no Umbriel |
| Brilho | LED `lcd-backlight` (máx. 16383), não a classe `backlight` |
| Cutout | câmera no topo central e cantos arredondados |
| Escala | começar em 2 (610×1356 lógico); 2.5 a testar; 3 não divide 1220 |
| Energia | 60 Hz, sem blur/sombras/shaders, DPMS por idle |

## Fases
0. GPU offscreen — **concluída**.
1. Fallback mínimo (cage/labwc + foot) com scanout real. Exige entregar o DRM master (autorização explícita).
2. Umbriel v1.1.0 vanilla.
3. Umbriel + Noctalia com as configs mobile.
4. Gestos, OSK, lock/suspend/idle, térmico e bateria.

## Riscos
- Scanout de buffers lineares da Mali no `mediatek-drm` ainda não provado.
- `libglvnd` puxa Mesa stock (ver `packaging/notes-libglvnd-mesa-kbase.md`).
- IRQ storm do touch (consumo), bugs recentes em escala fracionária, custo de blur em 3,3 Mpx.
- Xwayland fica desligado.
