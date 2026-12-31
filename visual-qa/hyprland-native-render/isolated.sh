#!/usr/bin/env bash
# Invoke only under a coordinated hardware lease and an external thermal supervisor.
# Input script lives in a private tmpfs, not the installed OS.
set -euo pipefail
[[ "$EUID" == 0 && $1 == /run/rodin-aq-test.*/canary.py && -r "$1" ]]
p=/home/rodin/.local/share/rodin-mobile-lab
d=${1%/*}
mkdir -m755 "$d"/{plasma,hypr,usr}
trap 'umount "$d/usr" 2>/dev/null || :; umount "$d/hypr" 2>/dev/null || :; umount "$d/plasma" 2>/dev/null || :' EXIT
mount -t erofs -o loop,ro,nosuid,nodev "$p/plasma-mobile-6.8.4-ci3-native/runtime.erofs" "$d/plasma"
mount -t erofs -o loop,ro,nosuid,nodev "$p/omarchy-mobile-native1/omarchy-combined.erofs" "$d/hypr"
mount -t overlay -o "ro,nosuid,nodev,lowerdir=$d/hypr/usr:$d/plasma/usr:/usr" overlay "$d/usr"
test -x "$d/usr/bin/Hyprland"
setpriv --reuid=1001 --regid=990 --clear-groups -- bwrap --clearenv --unshare-all --die-with-parent --new-session \
 --uid 1001 --gid 990 --ro-bind "$d/plasma" / --ro-bind "$d/usr" /usr --dev /dev --proc /proc \
 --tmpfs /tmp --tmpfs /run --dev-bind /dev/udmabuf /dev/udmabuf --ro-bind "$1" /tmp/canary.py \
 --setenv PATH /usr/bin --setenv LC_ALL C --setenv HOME /tmp --setenv XDG_CACHE_HOME /tmp \
 --setenv EGL_PLATFORM surfaceless --setenv LIBGL_ALWAYS_SOFTWARE 1 --setenv GALLIUM_DRIVER llvmpipe --setenv LP_NUM_THREADS 1 \
 -- /usr/bin/python3 -B /tmp/canary.py
