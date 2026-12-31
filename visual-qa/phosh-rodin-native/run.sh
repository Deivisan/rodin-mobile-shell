#!/usr/bin/env bash
set -euo pipefail
[ "$(uname -m)" = "aarch64" ] || { echo 'Rodin ARM64 obrigatório; PC não autorizado'; exit 2; }
[[ -e /dev/dri/card0 && -e /dev/mali0 ]] || { echo 'Rodin gráfico ausente; não executar'; exit 2; }
base=$(dirname "$(realpath "$0")")
root=$(realpath "$base/../runtime-root")
out=$(realpath "$base/../results")
install -d -m 700 "$out"/{runtime,home}
export LC_ALL=C
unset WAYLAND_DISPLAY DISPLAY XAUTHORITY
exec timeout -k 5 420 bwrap --unshare-all --die-with-parent --new-session --clearenv \
 --uid 1000 --gid 1000 --ro-bind "$root" / --dev /dev --proc /proc --tmpfs /run --tmpfs /tmp \
 --ro-bind "$base" /phosh-bench --bind "$out" /phosh-results \
 --bind "$out/runtime" /phosh-runtime --bind "$out/home" /home/lab --chdir /home/lab \
 --setenv PATH /usr/bin:/bin --setenv HOME /home/lab --setenv USER lab --setenv LC_ALL C.UTF-8 \
 --setenv XDG_RUNTIME_DIR /phosh-runtime --setenv XDG_SESSION_TYPE wayland --setenv XDG_CURRENT_DESKTOP Phosh:GNOME \
 --setenv WLR_BACKENDS headless --setenv WLR_HEADLESS_OUTPUTS 1 --setenv WLR_RENDERER pixman \
 --setenv LIBGL_ALWAYS_SOFTWARE 1 --setenv GSK_RENDERER cairo --setenv GDK_BACKEND wayland \
 --setenv NO_AT_BRIDGE 1 --setenv LP_NUM_THREADS 2 \
 -- bash -c '
    export DBUS_SESSION_BUS_ADDRESS=unix:path=/phosh-runtime/session-bus
    dbus-daemon --session --address="$DBUS_SESSION_BUS_ADDRESS" --fork
    echo "$DBUS_SESSION_BUS_ADDRESS" > /phosh-results/session-bus
    exec phoc --no-xwayland --socket rodin-phosh-headless -v -S -C /phosh-bench/phoc-portrait.ini -E /phosh-bench/session.sh'
