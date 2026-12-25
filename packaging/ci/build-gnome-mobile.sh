#!/usr/bin/env bash
# mutter-mobile + gnome-shell-mobile (o OSK do GNOME Mobile é o do próprio shell).
PRIMARY=gnome-shell-mobile
. "$(dirname "$0")/lib.sh"
install_deps "mutter gnome-shell" meson ninja git glib2-devel gobject-introspection python-docutils \
    sysprof wayland-protocols bash-completion gi-docgen asciidoc evolution-data-server \
    gnome-keybindings sassc
fetch mutter-mobile
fetch gnome-shell-mobile
meson_build mutter-mobile -Ddocs=false -Dinstalled_tests=false -Dtests=disabled
# O shell precisa enxergar o mutter recém-compilado no sistema (container descartável).
meson install -C "$WORK/mutter-mobile/build" --no-rebuild
meson_build gnome-shell-mobile -Dtests=false -Dman=false
package gnome-mobile
