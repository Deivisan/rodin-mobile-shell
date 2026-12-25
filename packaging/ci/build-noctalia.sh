#!/usr/bin/env bash
# Noctalia sempre; greeter e luciole quando EXTRAS=true.
PRIMARY=noctalia
. "$(dirname "$0")/lib.sh"
EXTRAS="${EXTRAS:-false}"
pkgs="noctalia"
[ "$EXTRAS" = true ] && pkgs="noctalia noctalia-greeter luciole"
install_deps "$pkgs" meson ninja nlohmann-json stb wayland-protocols
for c in $pkgs; do
    fetch "$c"
    meson_build "$c"
done
package noctalia
