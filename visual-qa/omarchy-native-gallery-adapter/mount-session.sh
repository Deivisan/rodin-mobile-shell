#!/usr/bin/bash
set -euo pipefail
base=/home/rodin/.local/share/rodin-mobile-lab/omarchy-mobile-native1
pbase=/home/rodin/.local/share/rodin-mobile-lab/plasma-mobile-6.8.4-ci3-native
run="$base/gallery3-test"
[[ $EUID == 0 && $(uname -m) == aarch64 && ! -e "$run" ]]
install -d -m755 "$run" "$run"/{plasma,qml,usr}
trap 'if [[ -n "${runner:-}" ]];then kill "$runner" 2>/dev/null||true;wait "$runner" 2>/dev/null||true;fi;umount "$run/usr" 2>/dev/null||true;umount "$run/qml" 2>/dev/null||true;umount "$run/plasma" 2>/dev/null||true' EXIT
mount -t erofs -o loop,ro,nosuid,nodev "$pbase/runtime.erofs" "$run/plasma"
mount -t erofs -o loop,ro,nosuid,nodev "$base/omarchy-qml-delta.erofs" "$run/qml"
mount -t overlay -o "ro,lowerdir=$run/qml/usr:$run/plasma/usr:/usr,nosuid,nodev" overlay "$run/usr"
test -x "$run/usr/bin/quickshell" && test -x "$run/usr/bin/kwin_wayland"
install -d -m700 -o 1001 -g990 "$run"/{result,result/runtime,result/home}
python3 "$base/qa3/readout.py" "$run/result/readout.json"; chown 1001:990 "$run/result/readout.json";chmod 444 "$run/result/readout.json"
setpriv --reuid=1001 --regid=990 --clear-groups -- "$base/qa3/launch-image.sh" "$run/plasma" "$run/usr" gallery3 "$run/result" >"$run/run.log" 2>&1 & runner=$!
for i in {1..60};do [[ -e "$run/result/ready" ]]&&break;kill -0 "$runner"||{ wait "$runner";exit 1; };sleep .5;done
test -f "$run/result/ready"
capture(){
 local step=$1
 setpriv --reuid=1001 --regid=990 --clear-groups -- taskset -c 3 nice -n19 timeout -k 2 15 /usr/bin/python3 "$base/qa3/capture-v0.py" "$run/result/runtime" "$step.png" >>"$run/captures.log" 2>&1
}
req(){
 local step=$1
 setpriv --reuid=1001 --regid=990 --clear-groups -- /bin/sh -c 'printf "%s\n" "$1" > "$2/request"' arg "$step" "$run/result"
 for i in {1..70};do [[ -e "$run/result/$step-ready" ]]&&{ [[ $(cat "$run/result/$step-ready") == 0 ]];return; };kill -0 "$runner"||return 1;sleep .25;done
 return 1
}
step(){ local n=$1; if req "$n";then capture "$n"||echo "CAPTURE FAIL $n" >>"$run/failures.txt";else echo "ACTION FAIL $n" >>"$run/failures.txt";fi; }
# Real stable UI, no hardware toggles. Test light theme at the end.
for n in home drawer search-terminal search-file search-calculator home-edit edit-apps edit-widgets edit-layout;do step "$n";done
req edit-done || true
for n in shade detail-battery detail-calendar detail-stats detail-weather detail-wifi detail-clipboard detail-speedtest;do step "$n";done
# Return from detail; controls can be dismissed by actual UI method.
req home || true
step notify; step notifications
req home || true
step power-menu; req power-close || true
# Power menu only view; close by restarting shell? The menu has own close on shade/gesture.
# Settings window should overlay home and preserve private theme.
for n in settings-home settings-appearance picker-theme picker-wallpaper picker-font settings-network settings-wifi settings-battery settings-display settings-about settings-storage settings-keyboard settings-apps settings-security settings-sound settings-bluetooth settings-activity;do step "$n";done
req close-settings || true
step files; step terminal; step tile
step wallpaper-arch; step theme-light
req lock-status || true
setpriv --reuid=1001 --regid=990 --clear-groups -- /bin/sh -c 'printf done > "$1/exit"' arg "$run/result"
wait "$runner"
