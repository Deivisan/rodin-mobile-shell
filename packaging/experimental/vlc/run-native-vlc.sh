#!/bin/bash
set -euo pipefail
umask 077
d=$1
[[ "$d" =~ ^/run/rodin-vlc-qa\.[a-zA-Z0-9]+$ && "$EUID" == 0 && $(stat -f -c %T "$d") == tmpfs ]]
test "$(uname -m)" = aarch64
test "$(uname -r)" = 6.6.166-android15-8-maybe-dirty-rodin-arch1
tr '\0' '\n' </proc/device-tree/compatible | grep -Fxq mediatek,MT6899
cd "$d"; sha256sum -c SHA256SUMS
[[ "${RODIN_EMU_SUPERVISED:-}" == 1 ]]
# The tested compositor image must already be prepared; never install it here.
base=${RODIN_PLASMA_STAGE:?absolute path to existing native Plasma stage}
[[ "$base" == /* && -f "$base/runtime.erofs" ]]
[[ $(stat -c %s "$base/runtime.erofs") == 381071360 ]]
[[ $(id -u rodin) == 1001 && $(getent group kvm | cut -d: -f3) == 990 ]]
mkdir -p "$d"/{img,union}
mount -t erofs -o loop,ro,nosuid,nodev "$base/runtime.erofs" "$d/img"
kw=; app=
cleanup() {
  if [[ -n "$app" ]]; then kill "$app" 2>/dev/null || :; wait "$app" 2>/dev/null || :; fi
  if [[ -n "$kw" ]]; then kill "$kw" 2>/dev/null || :; wait "$kw" 2>/dev/null || :; fi
  umount "$d/union" 2>/dev/null || :
  umount "$d/img" 2>/dev/null || :
}
trap cleanup EXIT
mount -t overlay -o "ro,lowerdir=$d/img/usr:/usr,nosuid,nodev" overlay "$d/union"
install -d -m700 -o1001 -g990 "$d"/{runtime,kw-home,vlc-home}
install -d -m755 "$d/qa"
printf 'lab:x:1001:990:Bench:/home/lab:/bin/sh\n' >"$d/qa/passwd"
printf 'lab:x:990:\n' >"$d/qa/group"
chmod 644 "$d/qa/passwd" "$d/qa/group"
idp=(setpriv --reuid=1001 --regid=990 --clear-groups)
"${idp[@]}" bwrap --unshare-all --die-with-parent --new-session --uid 1001 --gid 990 --ro-bind "$d/img" / --ro-bind "$d/union" /usr --dev /dev --proc /proc --tmpfs /tmp --tmpfs /run --dev-bind /dev/udmabuf /dev/udmabuf --bind "$d/runtime" /lab-runtime --bind "$d/kw-home" /home/lab --chdir /home/lab --clearenv --setenv HOME /home/lab --setenv USER lab --setenv PATH /usr/bin:/bin --setenv XDG_RUNTIME_DIR /lab-runtime --setenv XDG_SESSION_TYPE wayland --setenv XDG_CURRENT_DESKTOP KDE --setenv QT_QPA_PLATFORM wayland --setenv QT_QUICK_BACKEND software --setenv LIBGL_ALWAYS_SOFTWARE 1 --setenv LP_NUM_THREADS 1 --setenv LC_ALL C.UTF-8 -- /usr/bin/bash -c 'export DBUS_SESSION_BUS_ADDRESS=unix:path=/lab-runtime/plasma-bus; dbus-daemon --session --address="$DBUS_SESSION_BUS_ADDRESS" --fork; exec /usr/bin/kwin_wayland --virtual --socket rodin-plasma-native --width 640 --height 480 --output-count 1 --no-lockscreen --no-global-shortcuts' >kwin.log 2>&1 & kw=$!
for i in {1..70}; do [[ -S "$d/runtime/rodin-plasma-native" ]] && break; kill -0 "$kw"; sleep .2; done
[[ -S "$d/runtime/rodin-plasma-native" && -S "$d/runtime/plasma-bus" ]]
"${idp[@]}" env -u DISPLAY XDG_RUNTIME_DIR="$d/runtime" WAYLAND_DISPLAY=rodin-plasma-native wayland-info >protocols.log
grep -E "^interface: 'xdg_wm_base'" protocols.log
box=("${idp[@]}" bwrap --unshare-all --die-with-parent --new-session --uid 1001 --gid 990 --clearenv --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib /lib64 --proc /proc --dev /dev --tmpfs /run --tmpfs /tmp --dir /etc --ro-bind "$d/qa/passwd" /etc/passwd --ro-bind "$d/qa/group" /etc/group --ro-bind-try /etc/fonts /etc/fonts --ro-bind-try /etc/ld.so.cache /etc/ld.so.cache --ro-bind-try /usr/share/fonts /usr/share/fonts --bind "$d/runtime" /rt --bind "$d/vlc-home" /home/lab --ro-bind "$d/plugins" /plugins --ro-bind "$d/rodin-test-video.mp4" /qa/rodin-test-video.mp4 --setenv VLC_PLUGIN_PATH /plugins --setenv PATH /usr/bin:/bin --setenv HOME /home/lab --setenv LANG C --setenv WAYLAND_DISPLAY rodin-plasma-native --setenv XDG_RUNTIME_DIR /rt --setenv XDG_SESSION_TYPE wayland --setenv QT_QPA_PLATFORM wayland --setenv WAYLAND_DEBUG client --setenv LIBGL_ALWAYS_SOFTWARE 1 --setenv LP_NUM_THREADS 1)
"${box[@]}" -- /usr/bin/vlc --intf dummy --extraintf none --vout rodin_wl_shm --no-audio --aout dummy --no-one-instance --avcodec-hw=none --play-and-exit --no-video-title-show --no-snapshot-preview -vv /qa/rodin-test-video.mp4 >vlc.log 2>&1 & app=$!
found=0
for i in {1..35}; do
 if grep -F 'using vout display module "rodin_wl_shm"' vlc.log >/dev/null || grep -E 'wl_surface#[0-9]+\.attach\(wl_buffer#' vlc.log >/dev/null; then found=1; break; fi
 if ! kill -0 "$app" 2>/dev/null; then break; fi
 sleep .2
done
printf 'surface_submission_detected=%s\n' "$found"
if [[ "$found" = 1 ]]; then
 sleep .8
 "${idp[@]}" timeout -k 1 4 /usr/bin/python3 "$d/capture-native.py" "$d/runtime" frame1.png || :
 sleep 1.2
 "${idp[@]}" timeout -k 1 4 /usr/bin/python3 "$d/capture-native.py" "$d/runtime" frame2.png || :
fi
rc=0; wait "$app" || rc=$?; app=
printf 'vlc_rc=%s\n' "$rc"
grep -E 'using (vout window|vout display|video decoder) module|error:|wl_surface#[0-9]+\.attach\(wl_buffer#|xdg_surface#[0-9]+\.ack_configure' vlc.log | head -25 || :
grep -cE 'wl_surface#[0-9]+\.attach\(wl_buffer#' vlc.log || true
[[ "$rc" = 0 && "$found" = 1 ]]
