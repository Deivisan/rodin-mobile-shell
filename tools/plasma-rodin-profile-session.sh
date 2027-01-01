#!/usr/bin/env bash
# Candidate reusable launcher. Explicit bounded nested diagnostic only.
# No mounts, reboot, driver changes, global bus, device scale or seat changes.
set -euo pipefail
bundle=$(realpath "$(dirname "$0")/..")
if [[ ${1:-} == --verify ]]; then
    exec python3 "$bundle/tools/plasma-rodin-profile-assemble.py" verify "$bundle" "${@:2}"
fi
[[ $# == 1 && $1 == --diagnostic && ${RODIN_COORDINATED_TRIAL:-} == 1 ]] || { echo 'Manual coordinator-managed --diagnostic required; no autostart/release mode.' >&2; exit 64; }
[[ $(id -u) != 0 && $(uname -m) == aarch64 && $(uname -r) == 6.6.166*rodin* ]] || exit 65
root=${RODIN_RUNTIME_ROOT:?read-only EROFS mount}; usr=${RODIN_RUNTIME_USR:?read-only verified usr union}
mesa=${RODIN_MESA_PREFIX:?validated private Mesa-kbase prefix}; parent=${RODIN_PARENT_WAYLAND:?parent Wayland socket}
pscale=${RODIN_PARENT_SCALE:?measured parent scale}; cscale=${RODIN_KSCREEN_SCALE:?measured child KScreen scale}
width=${RODIN_LOGICAL_WIDTH:?measured child width};height=${RODIN_LOGICAL_HEIGHT:?measured child height}
[[ $width =~ ^[0-9]+$ && $height =~ ^[0-9]+$ && -S $parent && -d $mesa/lib && -c /dev/dri/card0 && -c /dev/mali0 && -c /dev/dma_heap/system ]] || exit 66
for p in "$root" "$usr"; do mountpoint -q "$p"; findmnt -n -o OPTIONS --target "$p" | grep -Eq '(^|,)ro(,|$)'; done
python3 "$bundle/tools/plasma-rodin-profile-assemble.py" verify "$bundle" --baseline-usr "$usr" --mesa-lib "$mesa/lib"
# Only the optional complete, verified VLC profile may precede the stock
# application entry. This data root is confined to the child below.
xdg_data_dirs=$(python3 "$bundle/tools/plasma-vlc-xdg.py" "$usr")
[[ $xdg_data_dirs == /usr/share || $xdg_data_dirs == /usr/share/rodin-mobile:/usr/share ]] || exit 66
# The external coordinator still owns hardware lease, parent focus, thermal/fault
# stop and rollback. This passive local check is secondary, never a thermal policy change.
read_thermal(){
  soc= bat=
  for z in /sys/class/thermal/thermal_zone*; do
    [[ -r $z/type && -r $z/temp ]] || continue
    read -r tag <"$z/type" || continue
    case $tag in soc_max) read -r soc <"$z/temp";; battery) read -r bat <"$z/temp";; esac
  done
  [[ $soc =~ ^[0-9]+$ && $bat =~ ^[0-9]+$ ]] && ((soc>0 && soc<120000 && bat>0 && bat<120000))
}
read_thermal; ((soc<50000 && bat<39000))
[[ ${XDG_RUNTIME_DIR:-} == /run/user/$(id -u) && -d $XDG_RUNTIME_DIR && $(stat -c %u "$XDG_RUNTIME_DIR") == $(id -u) ]] || exit 67
session=$(mktemp -d "$XDG_RUNTIME_DIR/rodin-plasma-qa.XXXXXX"); chmod 700 "$session"
proxy_pid= child=
cleanup(){
  [[ -z $child ]] || { kill "$child" 2>/dev/null || :; wait "$child" 2>/dev/null || :; }
  [[ -z $proxy_pid ]] || { kill "$proxy_pid" 2>/dev/null || :; wait "$proxy_pid" 2>/dev/null || :; }
  # Only this freshly-created private laboratory directory.
  [[ $session == "$XDG_RUNTIME_DIR"/rodin-plasma-qa.* ]] && rm -rf -- "$session"
}
trap cleanup EXIT; trap 'exit 143' TERM INT HUP
rt="$session/runtime"; h="$session/home"; preset="$session/presets"; mkdir -m700 "$rt" "$h" "$preset"
cp -a "$usr/share/plasma-mobile-device-presets/." "$preset/"
python3 "$bundle/tools/plasma-device-preset-normalize.py" "$bundle/configs/plasma-mobile-device-presets/xiaomi,rodin.conf" --nested --parent-scale "$pscale" --kscreen-scale "$cscale" > "$preset/xiaomi,rodin.conf"
args=()
# Flavor is selected at assembly; never bind an arbitrary driver or directory.
if [[ -f $bundle/config/kde-rodin.enabled ]]; then
    # Read pairing by default; only an explicit diagnostic opt-in changes
    # a fixed Breeze theme in the fresh lab HOME, before launching the shell.
    [[ ${RODIN_THEME_FOLLOW_BREEZE:-0} =~ ^[01]$ ]]
    args+=(--ro-bind "$bundle/tools/kde-rodin-theme.py" /lab-kde-rodin-theme.py
           --setenv RODIN_THEME_FOLLOW_BREEZE "${RODIN_THEME_FOLLOW_BREEZE:-0}")
    if [[ ${RODIN_CONFIRMED_PARENT_OUTPUT:-} == DSI-1 ]]; then
        # Never apply an internal camera hole to a virtual, docked or external output.
        # These checks apply only to this already-coordinated private DSI diagnostic.
        [[ $parent == /run/user/$(id -u)/wayland-0 ]]
        outs=$(WAYLAND_DISPLAY=wayland-0 umbriel outputs --json)
        python3 - "$outs" "$pscale" "$width" "$height" <<'PARENTGEOM'
import json,sys
outputs=json.loads(sys.argv[1]);o=next(v for v in outputs if v['name']=='DSI-1')
scale=float(sys.argv[2]); w,h=map(int,sys.argv[3:])
assert o.get('enabled') is True and o.get('powered') is True and o.get('focused') is True
assert abs(float(o['scale'])-scale)<.01 and 2.45<=scale<=3.3
assert abs(w - 1220/scale)<=1.1 and abs(h - 2712/scale)<=1.1
PARENTGEOM
        args+=(--setenv RODIN_PRIVATE_DSI_CHILD WL-0)
    elif [[ -n ${RODIN_CONFIRMED_PARENT_OUTPUT:-} ]]; then echo "not a supported internal output" >&2;exit 66; fi
    tile=usr/share/plasma/quicksettings/org.kde.plasma.quicksetting.battery/contents/ui/main.qml
    printf '%s  %s\n' '047c40b14be2464b5917c1398da32bcddc096fdb0556d78d7882d1f75e2a5cc7' "$usr/${tile#usr/}" | sha256sum --strict --status -c -
    args+=(--ro-bind "$bundle/kde-overlays/$tile" "/$tile")
    if [[ -f $bundle/config/kde-rodin-folio-home.enabled ]]; then
        layout=usr/share/plasma/shells/org.kde.plasma.mobileshell/contents/layout.js
        printf '%s  %s\n' 'ef178e4cbbabdb46218550e897ebe6b6d5570410ab5caf70027c1cf0bafb6c0e' "$usr/${layout#usr/}" | sha256sum --strict --status -c -
        args+=(--ro-bind "$bundle/kde-overlays/$layout" "/$layout")
    fi
    qm=usr/lib/qt6/qml/org/kde/plasma/private/mobileshell
    overlay=(ActionDrawer.qml actiondrawer/private/ContentContainer.qml actiondrawer/private/NotificationDrawer.qml libmobileshellplugin.so)
    if [[ -f $bundle/config/kde-rodin-qrc-handset.enabled ]]; then
        overlay+=(StatusBar.qml actiondrawer/private/QuickSettings.qml actiondrawer/private/QuickSettingsMinimizedDelegate.qml)
    fi
    for rel in "${overlay[@]}"; do
        [[ -f $usr/${qm#usr/}/$rel && -f $bundle/qrc/$qm/$rel ]]
        args+=(--ro-bind "$bundle/qrc/$qm/$rel" "/$qm/$rel")
    done
    args+=(--ro-bind "$bundle/tools/kde-rodin-seed.py" /lab-kde-rodin-seed.py
           --ro-bind "$bundle/locales" /lab-runtime/locales --setenv LOCPATH /lab-runtime/locales
           --setenv LANG pt_BR.UTF-8 --setenv LC_ALL pt_BR.UTF-8 --setenv LANGUAGE pt_BR:pt --setenv XKB_DEFAULT_MODEL abnt2 --setenv XKB_DEFAULT_LAYOUT br)
fi
if [[ ${RODIN_NM_STATUS_ONLY:-0} == 1 ]]; then
    mapfile -t active_profiles < <(python3 "$bundle/tools/plasma-nm-active-profiles.py")
    (( ${#active_profiles[@]}>=1 && ${#active_profiles[@]}<=8 ))
    proxy="$session/nm-bus"; (( ${#proxy}<100 ))
    "$bundle/tools/plasma-nm-readonly-proxy.sh" "$bundle/bin/xdg-dbus-proxy" unix:path=/run/dbus/system_bus_socket "$proxy" "${active_profiles[@]}" >"$session/nm-proxy.log" 2>&1 & proxy_pid=$!
    for _ in {1..20}; do [[ -S $proxy ]] && break; kill -0 "$proxy_pid"; sleep .2; done
    [[ -S $proxy ]]
    args+=(--ro-bind "$proxy" /lab-runtime/nm-system-bus --setenv DBUS_SYSTEM_BUS_ADDRESS unix:path=/lab-runtime/nm-system-bus)
fi
if [[ ${RODIN_NETWORK_ACCESS:-0} == 1 ]]; then
    # Existing routing only; profile explicitly opts in to sharing network namespace.
    args+=(--share-net --ro-bind "$(realpath /etc/resolv.conf)" /etc/resolv.conf)
fi
# Source only the pinned profile env after verification, in this child command.
# No changes are exported to parent's session or global environment.
while IFS='=' read -r key val; do [[ $key =~ ^[A-Z_][A-Z0-9_]*$ ]] && args+=(--setenv "$key" "$val"); done < "$bundle/config/gpu-diagnostic.env"
# The outer timeout is independent of systemd. Never change Umbriel focus/scale/DPMS.
timeout -k 5 150 taskset -c 0-7 bwrap --unshare-all --die-with-parent --new-session --uid "$(id -u)" --gid "$(id -g)" \
    --ro-bind "$root" / --ro-bind "$usr" /usr --dev /dev --proc /proc --tmpfs /tmp --tmpfs /run --ro-bind /sys /sys \
    --ro-bind "$bundle/candidate/usr/bin/kwin_wayland" /usr/bin/kwin_wayland --ro-bind "$bundle/candidate/usr/lib/libkwin.so.6.8.4" /usr/lib/libkwin.so.6.8.4 \
    --ro-bind "$bundle/overlays/TaskList.qml" /usr/share/kwin/effects/mobiletaskswitcher/contents/ui/TaskList.qml \
    --ro-bind "$preset" /usr/share/plasma-mobile-device-presets \
    --dir /dev/dri --dev-bind /dev/dri/card0 /dev/dri/card0 --dev-bind /dev/mali0 /dev/mali0 --dir /dev/dma_heap --dev-bind /dev/dma_heap/system /dev/dma_heap/system \
    --ro-bind "$mesa" /run/mesa-kbase --ro-bind "$bundle/config/mesa-kbase-vendor.json" /run/mesa-kbase-vendor.json \
    --bind "$rt" /lab-runtime --ro-bind "$parent" /lab-runtime/parent-wayland --bind "$h" /home/lab \
    --ro-bind "$bundle/config" /lab-profile-config --ro-bind "$bundle/tools/plasma-rodin-profile-child.sh" /lab-session-native.sh \
    --ro-bind "$bundle/tools/plasma-private-activation-env.sh" /lab-activate-env.sh \
    --ro-bind "$bundle/tools/plasma-private-wayland.py" /lab-private-wayland.py \
    --chdir /home/lab --clearenv --setenv HOME /home/lab --setenv USER "$(id -un)" --setenv PATH /usr/bin:/bin \
    --setenv XDG_RUNTIME_DIR /lab-runtime --setenv XDG_CONFIG_HOME /home/lab/.config --setenv XDG_CACHE_HOME /home/lab/.cache --setenv XDG_DATA_HOME /home/lab/.local/share \
    --setenv XDG_CONFIG_DIRS /home/lab/.config/plasma-mobile:/etc/xdg --setenv XDG_DATA_DIRS "$xdg_data_dirs" --setenv XDG_MENU_PREFIX plasma- \
    --setenv XDG_CURRENT_DESKTOP KDE --setenv KDE_FULL_SESSION true --setenv XDG_SESSION_TYPE wayland --setenv PLASMA_PLATFORM phone:handset \
    --setenv PLASMA_DEFAULT_SHELL org.kde.plasma.mobileshell --setenv QT_QPA_PLATFORMTHEME KDE --setenv QT_QPA_PLATFORM offscreen \
    --setenv QML_DISABLE_DISK_CACHE 1 --setenv QT_QUICK_CONTROLS_MOBILE true --setenv QT_QUICK_CONTROLS_STYLE org.kde.breeze \
    --setenv RODIN_LOGICAL_WIDTH "$width" --setenv RODIN_LOGICAL_HEIGHT "$height" --setenv LC_ALL C.UTF-8 \
    "${args[@]}" -- /usr/bin/bash /lab-session-native.sh & child=$!
while kill -0 "$child" 2>/dev/null; do
    read_thermal || { echo thermal_source_invalid >&2; exit 9; }
    (( soc<90000 && bat<39000 )) || { echo thermal_trial_stop >&2; exit 9; }
    sleep 2
done
rc=0; wait "$child" || rc=$?; child=; exit "$rc"
