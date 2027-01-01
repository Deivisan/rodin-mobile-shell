#!/usr/bin/env bash
# Run AFTER the isolated KWin listener is verified, BEFORE starting GUI apps.
# Never update the user's system/user-wide bus or a different runtime.
set -euo pipefail
[[ $# == 2 && ${HOME:-} == /home/lab &&
   ${XDG_RUNTIME_DIR:-} == /lab-runtime &&
   ${DBUS_SESSION_BUS_ADDRESS:-} == unix:path=/lab-runtime/plasma-bus &&
   ( ${WAYLAND_DISPLAY:-} == rodin-plasma-dsi || ${WAYLAND_DISPLAY:-} == wayland-0 ) &&
   ${QT_QPA_PLATFORM:-} == wayland && ! -v WAYLAND_SOCKET &&
   -S /lab-runtime/plasma-bus && ! -L /lab-runtime/plasma-bus &&
   -O /lab-runtime/plasma-bus ]] || { echo PRIVATE_BUS_GATE_REJECTED >&2; exit 2; }
listener=$(python3 /lab-private-wayland.py resolve "$1" "$2") || {
    echo PRIVATE_BUS_LISTENER_REJECTED >&2; exit 2
}
[[ $listener == "$WAYLAND_DISPLAY" ]] || { echo PRIVATE_BUS_LISTENER_REJECTED >&2; exit 2; }
busctl --timeout=5 --address="$DBUS_SESSION_BUS_ADDRESS" call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus UpdateActivationEnvironment 'a{ss}' 5 WAYLAND_DISPLAY "$WAYLAND_DISPLAY" QT_QPA_PLATFORM "$QT_QPA_PLATFORM" XDG_RUNTIME_DIR "$XDG_RUNTIME_DIR" QSG_RHI_BACKEND "${QSG_RHI_BACKEND:-opengl}" XDG_SESSION_TYPE wayland
echo PRIVATE_ACTIVATION_ENV_READY
