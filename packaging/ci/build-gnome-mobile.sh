#!/usr/bin/env bash
# mutter-mobile + gnome-shell-mobile (o OSK do GNOME Mobile é o do próprio shell).
PRIMARY=gnome-shell-mobile
. "$(dirname "$0")/lib.sh"
install_deps "mutter gnome-shell" meson ninja git glib2-devel gobject-introspection python-docutils \
    sysprof wayland-protocols bash-completion gi-docgen asciidoc evolution-data-server \
    gnome-keybindings sassc
fetch mutter-mobile
fetch gnome-shell-mobile
bundle=gnome-mobile
if [[ ${GNOME_RODIN:-0} == 1 ]]; then
    test "$(git -C "$WORK/mutter-mobile" rev-parse HEAD)" = de2880b1d52ed13ab6db3492738be6cb8d3ca683
    # The .27 pin knows top/bottom halves but its resize path assumes X/width.
    patch="$ROOT/configs/gnome-rodin/patch/mutter-portrait-split.patch"
    git -C "$WORK/mutter-mobile" apply --check "$patch"
    git -C "$WORK/mutter-mobile" apply "$patch"
    "$ROOT/configs/gnome-rodin/apply.sh" "$WORK/gnome-shell-mobile" "$STAGE"
    bundle=GNOME-Rodin
fi
meson_build mutter-mobile -Ddocs=false -Dinstalled_tests=false -Dtests=disabled
# O shell precisa enxergar o mutter recém-compilado no sistema (container descartável).
meson install -C "$WORK/mutter-mobile/build" --no-rebuild
meson_build gnome-shell-mobile -Dtests=false -Dman=false
package "$bundle"
