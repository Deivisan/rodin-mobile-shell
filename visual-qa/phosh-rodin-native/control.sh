#!/usr/bin/env bash
set -euo pipefail
[ "$(uname -m)" = aarch64 ] || { echo 'Rodin ARM64 obrigatório, sem PC'; exit 2; }
base=$(dirname "$(realpath "$0")")
root=$(realpath "$base/../runtime-root")
out=$(realpath "$base/../results")
read -r bus < "$out/session-bus"
[[ "$bus" == unix:* ]] || exit 2
display=rodin-phosh-headless
[[ -S "$out/runtime/$display" ]] || { echo 'No private socket'; exit 2; }
unset WAYLAND_DISPLAY DISPLAY XAUTHORITY
exec timeout -k 3 140 bwrap --unshare-all --die-with-parent --new-session --clearenv \
 --uid 1000 --gid 1000 --ro-bind "$root" / --dev /dev --proc /proc --tmpfs /tmp --tmpfs /run \
 --ro-bind "$base" /phosh-bench --bind "$out" /phosh-results \
 --bind "$out/runtime" /phosh-runtime --bind "$out/home" /home/lab --chdir /home/lab \
 --setenv PATH /usr/bin:/bin --setenv HOME /home/lab --setenv USER lab --setenv LC_ALL C.UTF-8 \
 --setenv XDG_RUNTIME_DIR /phosh-runtime --setenv XDG_SESSION_TYPE wayland --setenv XDG_CURRENT_DESKTOP Phosh:GNOME \
 --setenv WAYLAND_DISPLAY "$display" --setenv DBUS_SESSION_BUS_ADDRESS "$bus" \
 --setenv DBUS_SYSTEM_BUS_ADDRESS unix:path=/phosh-runtime/system-bus \
 --setenv GSK_RENDERER cairo --setenv LIBGL_ALWAYS_SOFTWARE 1 --setenv GDK_BACKEND wayland --setenv NO_AT_BRIDGE 1 \
 -- "$@"
