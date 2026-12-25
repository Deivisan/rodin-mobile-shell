# Plasma Mobile (2026-12-25)

- Tag v6.8.4 (01/12), alinhada com KWin e plasma-keyboard 6.8.4. Branch de desenvolvimento: `master`.
- ALARM: plasma-mobile 6.8.4-1, KWin 6.8.4, Qt 6.12.1, KF6 6.33.0.
- Base: KWin Wayland + Qt Quick/Kirigami; compositor próprio (não usa wlroots).
- Referências úteis: gestos de borda, quick settings, lock com PIN, convergência, `plasma-keyboard`.
- Custos: pilha grande (estimativa anterior de ~1,2 GB adicionais, não remedida) e KWin precisa de GBM/EGL funcionando no kbase: **não testado**.
- `latest` = última tag estável; para `master` use `custom_ref=master` (pode exigir KF6/KWin de desenvolvimento).

Fontes: https://invent.kde.org/plasma/plasma-mobile
