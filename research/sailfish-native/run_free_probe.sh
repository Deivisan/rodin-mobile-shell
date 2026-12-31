#!/usr/bin/env bash
# Run ON an already authenticated Rodin session as non-root. Expects a tar stream
# from a locally prepared prefix (only the 6 listed libraries and "probe").
set -euo pipefail
test "$(uname -m)" = aarch64
case "$(uname -r)" in 6.6.166*rodin*) ;; *) exit 2;; esac
tr '\0' '\n' </proc/device-tree/compatible | grep -Fxq 'mediatek,MT6899'
test "$(id -u)" != 0
d=$(mktemp -d /tmp/sf-free-probe.XXXXXXXX)
trap 'rm -rf -- "$d"' EXIT
( cd "$d"; tar --no-same-owner -xf - lib/ld-linux-aarch64.so.1 lib/libc.so.6 lib/libm.so.6 lib/libffi.so.8 lib/libwayland-client.so.0 lib/libwayland-server.so.0 probe )
# No host root or /dev bind, no system D-Bus, XDG runtime, home or network.
isolate=(bwrap --unshare-all --die-with-parent --new-session --clearenv --ro-bind "$d" /sf --proc /proc --chdir /sf --)
loader=(/sf/lib/ld-linux-aarch64.so.1 --inhibit-cache --library-path /sf/lib)
printf 'kernel=%s machine=%s nonroot=yes\n' "$(uname -r)" "$(uname -m)"
"${isolate[@]}" "${loader[@]}" --list /sf/probe | sed -E 's/\(0x[0-9a-f]+\)/(ASLR)/g'
timeout -k 1 8 "${isolate[@]}" "${loader[@]}" /sf/probe
