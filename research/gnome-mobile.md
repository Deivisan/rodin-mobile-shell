# GNOME Mobile (2026-12-25)

- Os forks mudaram para o grupo `World/MobileShell` (os caminhos antigos `verdre/*` redirecionam): `gnome-shell-mobile`, `mutter-mobile`, `gnome-settings-daemon-mobile`.
- Branches `mobile` e `mobile-51` atualizadas em 25/12, além de `lorbus/mobile-*-{51,52}`. Não há tags: o CI fixa commits de `mobile-51`.
- ALARM: gnome-shell 51.2 e mutter 51.2, base compatível com `mobile-51`.
- OSK é o do próprio gnome-shell; não precisa de Stevia.
- `gnome-settings-daemon-mobile` ainda não é compilado (usa o do ALARM).
- Registro anterior do port: mutter 51 recusou `scale=3` em 1220 px de largura.

Fontes: https://gitlab.gnome.org/World/MobileShell
