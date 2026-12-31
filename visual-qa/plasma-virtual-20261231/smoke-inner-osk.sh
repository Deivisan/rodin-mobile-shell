#!/usr/bin/env bash
set -eu
ulimit -c 0
export DBUS_SESSION_BUS_ADDRESS="unix:path=$XDG_RUNTIME_DIR/plasma-bus"
bus_pid=$(dbus-daemon --session --address="$DBUS_SESSION_BUS_ADDRESS" --fork --print-pid)
server=
trap 'if [[ -n "$server" ]]; then kill "$server" 2>/dev/null || true; fi; kill "$bus_pid" 2>/dev/null || true' EXIT
# Session services are spawned from D-Bus with Qt offscreen; upfront kactivitymanagerd
# prevents a daemon from trying Wayland before the dedicated compositor exists.
timeout 20 kbuildsycoca6 --noincremental || true
/usr/lib/kactivitymanagerd &
QT_QPA_PLATFORM=wayland kwin_wayland --virtual --socket rodin-plasma-nested --width 610 --height 1356 --output-count 1 --no-lockscreen --no-global-shortcuts --inputmethod /usr/bin/plasma-keyboard "plasmashell -p org.kde.plasma.mobileshell" &
server=$!
for ((i=0;i<140;i++)); do
  kill -0 "$server" 2>/dev/null || break
  if [[ -S "$XDG_RUNTIME_DIR/rodin-plasma-nested" ]]; then
    echo SOCKET_PRESENT
  fi
  sleep 1
done
wait "$server"
