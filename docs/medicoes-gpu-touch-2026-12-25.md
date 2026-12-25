# Medições no aparelho — 2026-12-25 (somente leitura, nada instalado)

## Touch (Goodix, `/dev/input/event0`)
- Duas janelas de ~5 s sem toque: **676 IRQs (~135,1 IRQ/s)** e **0 bytes / 0 eventos evdev**.
- O storm fica no nível de IRQ: não polui o Wayland, mas custa energia/CPU (correção pendente no kernel/DT).

## EGL/GLES2 + GBM offscreen (mesa-kbase) — PASS
Surfaceless (`0x31DD`) e `/dev/dri/card0`:

| Campo | Valor |
|---|---|
| GL_VENDOR | Mesa |
| GL_RENDERER | Mali-G720 MC7 (Panfrost) |
| GL_VERSION | OpenGL ES 3.1 Mesa 26.3.0-devel (git-2f7cea2a59) |
| GLSL | OpenGL ES GLSL ES 3.10 |

- 8 formatos (`AR30 XR30 AR24 XR24 RG16 AB4H XB4H AR15`) passaram em `gbm_surface` 64×64, modifier linear `0x0`, `glGetError=0`.
- GBM direto em `/dev/mali0` falha (`EGL_NOT_INITIALIZED`).
- Env obrigatório: ver `packaging/notes-libglvnd-mesa-kbase.md`.

## PanVK offscreen — PASS
`Mali-G720 MC7`, `panvk`, Mesa 26.3.0-devel, apiVersion 1.4.0, sem llvmpipe. Requer `PANVK_KBASE_DEVICE=/dev/mali0` e `PAN_KMOD_RESTRICT_TO_BACKENDS=kbase`.

## Não medido
Scanout em display real, desempenho, térmico e consumo.
