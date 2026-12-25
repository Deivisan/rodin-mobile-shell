#!/usr/bin/env bash
# Noctalia sempre; greeter e luciole quando EXTRAS=true.
PRIMARY=noctalia
. "$(dirname "$0")/lib.sh"
EXTRAS="${EXTRAS:-false}"
pkgs="noctalia"
[ "$EXTRAS" = true ] && pkgs="noctalia noctalia-greeter luciole"
install_deps "$pkgs" meson ninja nlohmann-json stb wayland-protocols

# Patch de brilho por LED (/sys/class/leds/lcd-backlight) do rodin.
# Obrigatório no pinned v5.8.0. Em outra ref (custom_ref/latest), se não aplicar limpo,
# o build segue sem o patch e registra PATCH_BRIGHTNESS_LED=skipped no BUILDINFO.
apply_brightness_patch() {
    local patch="$ROOT/patches/noctalia/0001-brightness-led-fallback.patch"
    local src="$WORK/noctalia"
    if git -C "$src" apply --check "$patch" 2>/dev/null; then
        git -C "$src" apply --verbose "$patch"
        note "PATCH_BRIGHTNESS_LED=applied"
        return 0
    fi
    if [ "$MODE" = pinned ] && [ -z "$CUSTOM_REF" ]; then
        echo "erro: patch de brilho LED não aplica no Noctalia pinned" >&2
        git -C "$src" apply --check --verbose "$patch" || true
        return 1
    fi
    echo "::warning::patch de brilho LED não aplica nesta ref do Noctalia; seguindo sem o patch"
    note "PATCH_BRIGHTNESS_LED=skipped (não aplica nesta ref)"
}

for c in $pkgs; do
    fetch "$c"
    if [ "$c" = noctalia ]; then
        apply_brightness_patch
    fi
    meson_build "$c"
done
# Plugins locais (rodin/dynamic-island, notoxus/media-island) dentro do tarball,
# em usr/share/rodin-mobile-shell/noctalia-plugins.
packaging_dir="$(dirname "$0")/.."
"$packaging_dir/bundle-noctalia-plugins.sh" --stage "$STAGE"
package noctalia
