#!/usr/bin/env bash
PRIMARY=umbriel
. "$(dirname "$0")/lib.sh"
# makedepends conforme o PKGBUILD oficial do Arch
install_deps "umbriel" meson ninja nlohmann-json wayland-protocols
fetch umbriel
meson_build umbriel -Dinit=systemd -Dtests=disabled
package umbriel
