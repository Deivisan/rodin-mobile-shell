#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run only in a disposable unprivileged nested CI environment, never on DSI.
set -euo pipefail
[[ ${RODIN_NATIVE_MIR_VIRTUAL_ONLY:-} == 1 && -n ${GITHUB_ACTIONS:-} && $(id -u) != 0 && ! -d /dev/dri && ! -d /dev/input && ! -S /run/dbus/system_bus_socket ]] || { echo "NESTED_CI_WITHOUT_KMS_AND_SYSTEM_BUS_ONLY"; exit 2; }
p=$(cd -- "$(dirname -- "$0")" && pwd)
prefix=/opt/lomiri-rodin
parent=${1:?absolute path to a dedicated parent Wayland socket}
[[ $parent = /* && -S $parent ]] || exit 2
tmp=$(mktemp -d)
chmod 700 "$tmp"
server=
trap 'if [[ -n $server ]]; then kill "$server" 2>/dev/null || true; fi; rm -rf -- "$tmp"' EXIT
export XDG_RUNTIME_DIR="$tmp"
export HOME="$tmp"
export XDG_CONFIG_HOME="$tmp/config"
export WAYLAND_DISPLAY=rodin-mir-qa
export LD_LIBRARY_PATH="$prefix/lib"
unset DISPLAY DBUS_SESSION_BUS_ADDRESS DBUS_SYSTEM_BUS_ADDRESS
# Exactly the nested output, input and generic renderer. No fallback to KMS.
export MIR_SERVER_PLATFORM_DISPLAY_LIBS=mir:wayland MIR_SERVER_PLATFORM_INPUT_LIB=mir:wayland
export MIR_SERVER_PLATFORM_RENDERING_LIBS=mir:egl-generic
xml="$(pkg-config --variable=pkgdatadir wayland-protocols)/stable/xdg-shell/xdg-shell.xml"
wayland-scanner client-header "$xml" "$tmp/xdg-shell-client-protocol.h"
wayland-scanner private-code "$xml" "$tmp/xdg-shell-protocol.c"
cc -Wall -Wextra -Werror -I"$tmp" $(pkg-config --cflags wayland-client) "$p/frame-client.c" "$tmp/xdg-shell-protocol.c" $(pkg-config --libs wayland-client) -o "$tmp/client"
"$prefix/bin/miral-shell" --wayland-host="$parent" --enable-x11=false > "$tmp/mir.log" 2>&1 &
server=$!
for ((i=0; i<100; i++)); do
  kill -0 "$server" || { cat "$tmp/mir.log"; exit 1; }
  [[ -S "$tmp/$WAYLAND_DISPLAY" ]] && break
  sleep .1
done
test -S "$tmp/$WAYLAND_DISPLAY"
timeout 10s "$tmp/client" rodin-probe-a > "$tmp/a.log" & a=$!
timeout 10s "$tmp/client" rodin-probe-b > "$tmp/b.log" & b=$!
wait "$a"; wait "$b"
grep -Fx 'FRAME_OK rodin-probe-a' "$tmp/a.log"
grep -Fx 'FRAME_OK rodin-probe-b' "$tmp/b.log"
grep -E 'Selected display driver:.*mir:wayland' "$tmp/mir.log"
kill -0 "$server"
echo "MIR_WAYLAND_TWO_FRAME_CALLBACKS_PASS_ONLY"
# This gate proves virtual compositor frames only; no DSI/Mali/QtMir or app UX.
