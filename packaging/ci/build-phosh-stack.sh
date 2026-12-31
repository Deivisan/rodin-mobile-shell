#!/usr/bin/env bash
PRIMARY=phosh
. "$(dirname "$0")/lib.sh"
install_deps "phoc stevia phosh" meson ninja git glib2-devel glslang python-docutils \
    vulkan-headers wayland-protocols hwdata libliftoff seatd dconf python-gobject xdg-user-dirs
fetch phoc
fetch stevia
fetch phosh
rodin=0
if [[ $MODE == pinned && -z $CUSTOM_REF ]]; then
    [[ $(uname -m) == aarch64 ]]
    [[ $(git -C "$WORK/phoc" rev-parse HEAD) == caebbe49fc18ae34af73e8517ced4313000ab65c ]]
    "$ROOT/profiles/phosh-rodin/apply.sh" "$WORK"
    note "rodin_source_commit=$(git -C "$ROOT" rev-parse HEAD)"
    sha256sum "$ROOT"/profiles/phosh-rodin/patches/*.patch >> "$DIST/BUILDINFO"
    rodin=1
fi
# phoc embute o próprio wlroots (subprojeto estático), como no PKGBUILD do Arch.
# libinput 1.33 adiciona um switch que o wlroots embutido não trata (-Werror=switch).
meson_build phoc -Dwlroots:default_library=static -Dwlroots:werror=false
meson_build stevia -Duim=disabled -Dgovarnam=disabled
meson_build phosh --libexecdir=/usr/lib/phosh -Dphoc_tests=disabled
if [[ $rodin == 1 ]]; then
    "$ROOT/packaging/ci/package-phosh-native.sh" "$WORK" "$STAGE" "$DIST"
else
    package phosh-stack
fi
