#!/usr/bin/env bash
set -euo pipefail
export HOME=/home/gnome
export XDG_CONFIG_HOME="$HOME/.config"
export XDG_CACHE_HOME=/run/rodin-gnome-cache
export XDG_DATA_HOME="$HOME/.local/share"
export XDG_RUNTIME_DIR=/run/rodin-gnome-runtime
export XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=GNOME XDG_SESSION_DESKTOP=gnome GNOME_SHELL_SESSION_MODE=user GDK_BACKEND=wayland
export LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=2 GALLIUM_DRIVER=llvmpipe GSK_RENDERER=cairo
export GSETTINGS_BACKEND=memory
export NO_AT_BRIDGE=1
unset DISPLAY WAYLAND_DISPLAY
umask 077
mkdir -p "$HOME" "$XDG_RUNTIME_DIR" "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME"
test ! -e /dev/dri && test ! -e /run/dbus/system_bus_socket
if [[ ${1:-} != --bus ]]; then
  exec dbus-run-session -- /usr/bin/bash "$0" --bus
fi
test -n "${DBUS_SESSION_BUS_ADDRESS:-}"
export DBUS_SYSTEM_BUS_ADDRESS=unix:path=/run/rodin-gnome-system-bus
dbus-daemon --config-file=/qa/private-system-bus.conf --fork
/usr/bin/python /qa/fixture-chassis.py >/lab/chassis.log 2>&1 &
for _ in $(seq 1 24); do
  if gdbus call --system --dest org.freedesktop.hostname1 --object-path /org/freedesktop/hostname1 \
      --method org.freedesktop.DBus.Properties.Get org.freedesktop.hostname1 Chassis 2>/dev/null |
      grep -q handset; then
    chassis_ready=1
    break
  fi
  sleep 0.25
done
test "${chassis_ready:-0}" = 1
mkdir -p "$XDG_DATA_HOME/applications"
for tag in A B; do
  cat > "$XDG_DATA_HOME/applications/org.rodin.lab.Fixture$tag.desktop" <<DESKTOP
[Desktop Entry]
Name=Rodin QA $tag
Type=Application
Exec=/usr/bin/python /qa/gtk-fixture.py $tag
Icon=utilities-terminal
Terminal=false
Categories=Utility;
DESKTOP
done
test -S /run/rodin-gnome-system-bus
printf 'version=%s\n' "$(gnome-shell --version)"
if [[ ${RODIN_GNOME_VISUAL:-0} == 1 ]]; then
  pipewire >/lab/pipewire.log 2>&1 &
  for _ in $(seq 1 20); do test ! -S "$XDG_RUNTIME_DIR/pipewire-0" || break; sleep 0.25; done
  test -S "$XDG_RUNTIME_DIR/pipewire-0"
  wireplumber >/lab/wireplumber.log 2>&1 &
fi
log=/lab/gnome-shell.log
rm -f "$log"
gnome-shell --wayland --headless --no-x11 --virtual-monitor=450x1000@60 --wayland-display=rodin-gnome-nested >"$log" 2>&1 &
pid=$!
cleanup() { kill "$pid" 2>/dev/null || :; wait "$pid" 2>/dev/null || :; }
trap cleanup EXIT INT TERM
for _ in $(seq 1 35); do
  if [[ -S "$XDG_RUNTIME_DIR/rodin-gnome-nested" ]] &&       gdbus call --timeout 1 --session --dest org.gnome.Mutter.DisplayConfig       --object-path /org/gnome/Mutter/DisplayConfig --method org.gnome.Mutter.DisplayConfig.GetCurrentState       >/lab/monitor-state.txt 2>/lab/monitor-state.stderr; then
    break
  fi
  kill -0 "$pid" 2>/dev/null || { cat "$log"; echo "shell exited before monitor"; exit 1; }
  sleep 1
done
test -S "$XDG_RUNTIME_DIR/rodin-gnome-nested" || { cat "$log"; exit 1; }
test -s /lab/monitor-state.txt || { cat "$log"; cat /lab/monitor-state.stderr; exit 1; }
export WAYLAND_DISPLAY=rodin-gnome-nested
wayland-info > /lab/wayland-info.txt
awk '/interface: .wl_output./{p=1;print;next}; p&&/interface:/{p=0}; p{print}' /lab/wayland-info.txt
grep -Eq '450x1000|450, 1000' /lab/monitor-state.txt
grep -Eq 'width: 450 px, height: 1000 px|width: 450, height: 1000' /lab/wayland-info.txt
ps -eo comm | grep -Fxq Xwayland && { echo "unexpected Xwayland"; exit 1; }
printf 'PASS: ARM64 GNOME Shell, 450x1000, independent headless Wayland output/client and no Xwayland\n'

if [[ ${RODIN_GNOME_VISUAL:-0} == 1 ]]; then
  /usr/bin/python /qa/capture-and-gesture.py
fi
