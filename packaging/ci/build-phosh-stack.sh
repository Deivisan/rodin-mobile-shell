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
    "$ROOT/profiles/phosh-rodin/apply.sh" "$WORK"
    rodin=1
fi
# phoc embute o próprio wlroots (subprojeto estático), como no PKGBUILD do Arch.
# libinput 1.33 adiciona um switch que o wlroots embutido não trata (-Werror=switch).
meson_build phoc -Dwlroots:default_library=static -Dwlroots:werror=false
meson_build stevia -Duim=disabled -Dgovarnam=disabled
meson_build phosh --libexecdir=/usr/lib/phosh -Dphoc_tests=disabled
if [[ $rodin == 1 ]]; then
    # Historical standalone tar is intentionally self-contained. The ALPM
    # profile recipe uses --alpm instead; never mix this tar with pacman files.
    "$ROOT/profiles/phosh-rodin/stage.sh" --bundle-legacy "$STAGE"
    python3 "$ROOT/profiles/phosh-rodin/tests/profile.py" "$STAGE"
    package phosh-rodin
else
    package phosh-stack
fi
