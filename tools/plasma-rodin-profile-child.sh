#!/usr/bin/env bash
# Runs only inside the disposable bwrap child of a coordinator-managed lab trial.
set -euo pipefail
ulimit -c 0
[[ $HOME == /home/lab && $XDG_RUNTIME_DIR == /lab-runtime && $QT_QPA_PLATFORM == offscreen && ${PAN_MESA_DEBUG:-} == sync && ${KWIN_RENDER_NODES:-} == /dev/dri/card0 ]]
[[ -c /dev/dri/card0 && -c /dev/mali0 && ! -e /dev/dri/card1 && ! -e /dev/input/event0 ]]
LD_BIND_NOW=1 /usr/lib/ld-linux-aarch64.so.1 --list /usr/bin/kwin_wayland >/dev/null
export DBUS_SESSION_BUS_ADDRESS=unix:path=/lab-runtime/plasma-bus
bus_pid=$(dbus-daemon --session --address="$DBUS_SESSION_BUS_ADDRESS" --fork --print-pid)
server= manager=
cleanup(){ [[ -z $server ]] || kill "$server" 2>/dev/null || :; [[ -z $manager ]] || kill "$manager" 2>/dev/null || :; kill "$bus_pid" 2>/dev/null || :; }
trap cleanup EXIT; trap 'exit 143' TERM INT HUP
mkdir -p -m700 /home/lab/.config
cp /lab-profile-config/plasmamobilerc.fragment /home/lab/.config/plasmamobilerc
# Let envmanager select the actual stage-specific device preset first.
timeout 15 plasma-mobile-envmanager --apply-settings
# Preserve generated keys; only merge the verified fragments into the private HOME.
python3 - <<'PY'
from pathlib import Path
import configparser
for file in ('plasmamobilerc','kdeglobals','kwinrc'):
 dest=Path('/home/lab/.config')/file; rows=dest.read_text().splitlines() if dest.exists() else []
 c=configparser.ConfigParser(interpolation=None);c.optionxform=str;c.read('/lab-profile-config/'+file+'.fragment')
 for section in c.sections():
  header='['+section+']'
  if header not in rows: rows+=['',header]
  i=rows.index(header)+1;j=next((k for k in range(i,len(rows)) if rows[k].startswith('[')),len(rows));values=dict(c[section])
  rows[i:j]=[l for l in rows[i:j] if l.split('=',1)[0] not in values]+[k+'='+v for k,v in values.items()]
 dest.write_text('\n'.join(rows)+'\n');dest.chmod(0o600)
PY
if [[ -f /lab-profile-config/kde-rodin.enabled ]]; then
    [[ $(locale charmap) == UTF-8 && ${LANG:-} == pt_BR.UTF-8 ]]
    if [[ ${RODIN_PRIVATE_DSI_CHILD:-} == WL-0 ]]; then
        printf '[Panel]\ninternalOutput=WL-0\n' >"$HOME/.config/kde-rodin.ini"
    fi
    if [[ -x /usr/bin/konsole ]]; then
        # New disposable KDE-Rodin home only. Preserve any other Konsole profile.
        bash /lab-profile-config/kde-rodin-konsole-seed.sh
    fi
    python3 /lab-kde-rodin-seed.py --ephemeral-home "$HOME" --applications /usr/share/applications
    if [[ ${RODIN_THEME_FOLLOW_BREEZE:-0} == 1 ]]; then
        python3 /lab-kde-rodin-theme.py --follow-breeze
    else
        python3 /lab-kde-rodin-theme.py || echo '{"pairing":"unknown","panel_pixels":"NOT_TESTED"}'
    fi
fi
/usr/lib/kactivitymanagerd & manager=$!
QT_QPA_PLATFORM=wayland kwin_wayland --wayland-display /lab-runtime/parent-wayland --fullscreen \
    --socket rodin-plasma-dsi --width "$RODIN_LOGICAL_WIDTH" --height "$RODIN_LOGICAL_HEIGHT" --output-count 1 \
    --no-lockscreen --inputmethod /usr/bin/plasma-keyboard 'plasmashell -p org.kde.plasma.mobileshell' &
server=$!
for _ in {1..40}; do
    kill -0 "$server"
    if [[ ! -e /lab-runtime/rodin-plasma-dsi && -S /lab-runtime/wayland-0 ]]; then
        python3 - "$server" <<'PY' || true
import os,pathlib,stat,sys
p=pathlib.Path('/proc')/sys.argv[1];r=pathlib.Path('/lab-runtime');a=r/'wayland-0'
assert r.stat().st_uid==os.getuid() and (r.stat().st_mode&0o777)==0o700
assert stat.S_ISSOCK(a.stat().st_mode) and a.stat().st_uid==os.getuid()
xs=[l.split() for l in (p/'net/unix').read_text().splitlines()]
inodes={x[6] for x in xs if len(x)==8 and x[5]=='01' and x[7]==str(a)}
assert len(inodes)==1
fds=set()
for f in (p/'fd').iterdir():
 try:fds.add(os.readlink(f))
 except OSError:pass
assert 'socket:['+next(iter(inodes))+']' in fds
os.symlink('wayland-0',r/'rodin-plasma-dsi')
PY
    fi
    [[ -S /lab-runtime/rodin-plasma-dsi ]] && break
    sleep 1
done
[[ -S /lab-runtime/rodin-plasma-dsi ]]
export WAYLAND_DISPLAY=rodin-plasma-dsi QT_QPA_PLATFORM=wayland
/lab-activate-env.sh
info=$(busctl --timeout=5 --address="$DBUS_SESSION_BUS_ADDRESS" call org.kde.KWin /KWin org.kde.KWin supportInformation)
grep -q 'Mali-G720' <<< "$info"
# A KWin window alone is insufficient; the Plasma shell must be resident.
for _ in {1..10}; do
    if busctl --timeout=3 --address="$DBUS_SESSION_BUS_ADDRESS" call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus NameHasOwner s org.kde.plasmashell | grep -q 'b true'; then break; fi
    kill -0 "$server"; sleep 1
done
busctl --timeout=3 --address="$DBUS_SESSION_BUS_ADDRESS" call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus NameHasOwner s org.kde.plasmashell | grep -q 'b true'
printf 'PLASMA_PRIVATE_SESSION_READY_MALI_DIAGNOSTIC\n'
wait "$server"
