#!/usr/bin/env bash
set -euo pipefail
ROOT=$(realpath "$(dirname "$0")/rootfs")
BASE=$(dirname "$ROOT")
mode=${1:-virtual}
rt="$BASE/runtime-$mode"
mkdir -p "$rt" "$BASE/home-$mode"
chmod 700 "$rt" "$BASE/home-$mode"
# Dedicated socket per run, no host Wayland socket or host D-Bus, no physical display.
args=(--unshare-all --die-with-parent --new-session --uid 1000 --gid 1000 --ro-bind "$ROOT" / --dev /dev --proc /proc --tmpfs /tmp --tmpfs /run --bind "$rt" /lab-runtime --bind "$BASE/home-$mode" /home/lab --setenv HOME /home/lab --setenv USER lab --setenv PATH /usr/bin:/bin --setenv XDG_RUNTIME_DIR /lab-runtime --setenv XDG_CACHE_HOME /home/lab/.cache --setenv XDG_CONFIG_HOME /home/lab/.config --setenv XDG_DATA_HOME /home/lab/.local/share --setenv XDG_SESSION_TYPE wayland --setenv XDG_CURRENT_DESKTOP KDE --setenv KDE_FULL_SESSION true --setenv XDG_DATA_DIRS /usr/share --setenv QT_QPA_PLATFORM offscreen --setenv PLASMA_PLATFORM phone:handset --setenv QT_QUICK_CONTROLS_MOBILE true --setenv QT_QUICK_CONTROLS_STYLE org.kde.breeze --setenv LIBGL_ALWAYS_SOFTWARE 1 --setenv LP_NUM_THREADS 2 --setenv LC_ALL C)
if [[ "$mode" = virtual-sw ]]; then
  args+=(--dev-bind /dev/udmabuf /dev/udmabuf)
fi
if [[ "$mode" = virtual-render ]]; then
  # Render node only; never bind card*, keyboard, physical output or /dev/input.
  args+=(--ro-bind /sys /sys --dir /dev/dri --dev-bind /dev/dri/renderD128 /dev/dri/renderD128)
fi
# Source KDE nested example omits XWayland. Virtual backend does not take display master.
exec nice -n 10 timeout -k 3 150 bwrap --clearenv "${args[@]}" -- /usr/bin/bash /lab-smoke-inner.sh
