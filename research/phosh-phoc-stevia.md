# Phosh / Phoc / Stevia (2026-12-25)

- Phosh v0.59.0 e Phoc v0.59.0 (15/11), Stevia v0.59.0 (14/11). gmobile v0.7.5. ALARM já empacota os três em 0.59.0.
- Phoc usa wlroots (embutido no build do Arch), tem gestos, cutouts (`xx-cutouts-v1`) e output power; Phosh é GTK3.
- Stevia: OSK via input-method v2 + virtual keyboard. Squeekboard está parado (1.43.1).
- É a referência mais madura para telefone e o port postmarketOS do aparelho já a usou, com: shim EGL (evitar pixman), correção de backlight por LED, perfil de cutout no gmobile, layout `br` no Stevia e `scale 2 @ 60 Hz`.

Reaproveitar: comportamento de lock/power/chamadas, feedbackd, OSK (inclusive no Umbriel).

Fontes: https://gitlab.gnome.org/World/Phosh
