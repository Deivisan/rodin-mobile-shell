#!/usr/bin/env bash
PRIMARY=phosh
. "$(dirname "$0")/lib.sh"
install_deps "phoc stevia phosh" meson ninja git glib2-devel glslang python-docutils \
    vulkan-headers wayland-protocols hwdata libliftoff seatd
fetch phoc
fetch stevia
fetch phosh
# phoc embute o próprio wlroots (subprojeto estático), como no PKGBUILD do Arch.
# libinput 1.33 adiciona um switch que o wlroots embutido não trata (-Werror=switch).
meson_build phoc -Dwlroots:default_library=static -Dwlroots:werror=false
meson_build stevia -Duim=disabled -Dgovarnam=disabled
meson_build phosh --libexecdir=/usr/lib/phosh -Dphoc_tests=disabled
package phosh-stack
