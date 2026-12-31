# Referências de UX e alternativas (tags consultadas em 2026-12-25)

| Projeto | Última tag | Base | O que aproveitar |
|---|---|---|---|
| Omarchy | v4.6.3 | Arch + Hyprland + Quickshell (desktop) | defaults separados de config do usuário, temas, migrações versionadas |
| Sxmo (sxmo-utils) | 1.19.0 | sway/dwl | botões físicos, menus, suspensão agressiva |
| lisgd | 0.4.0 | evdev | gestos de borda sem patch no compositor |
| wvkbd | v0.21.1 | layer-shell + virtual keyboard | OSK leve, retrato/paisagem |
| Lomiri | 0.6.90 | Mir + Qt 5 | gestos de borda e convergência |
| Niri | v26.04 | Smithay (não wlroots) | modelo de rolagem |
| Cage | v0.3.1 | wlroots | kiosk para o primeiro scanout |
| Labwc | 0.20.3 | wlroots | stacking leve de fallback |
| Sway | 1.12 | wlroots | tiling com touch básico |
| MangoWM | 0.19.22 | wlroots | muito volátil; Noctalia tem backend |
| postmarketOS / Nura | — | — | perfis de dispositivo e catálogo de shells mobile |

Sem VT, qualquer um deles precisa de sessão por systemd ou greetd com `vt = "none"`. Sem `renderD*`, todos dependem do caminho GBM no nó primário.

[Omarchy Mobile: adaptações, kernels e prova virtual](omarchy-mobile.md).
