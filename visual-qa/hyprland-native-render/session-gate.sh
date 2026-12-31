#!/usr/bin/env bash
# Run inside the private Rodin mount + user/PID namespace, never from the active session.
# /tmp/hypr-candidate is the extracted/verified CI overlay; /tmp/hypr-qa owns scripts; /tmp/hypr-result is ephemeral.
set -euo pipefail
umask 077;ulimit -c 0
[[ $(uname -m) == aarch64 && $UID != 0 && ${XDG_RUNTIME_DIR:-} == /tmp/hypr-runtime && $HOME == /home/lab ]]
[[ ! -e /dev/dri && ! -e /dev/mali0 && -c /dev/udmabuf && ${LIBGL_ALWAYS_SOFTWARE:-} == 1 && ${LP_NUM_THREADS:-} == 1 ]]
[[ ! -e $XDG_RUNTIME_DIR/omarchy-bus && ! -e $XDG_RUNTIME_DIR/rodin-omarchy-qml && -w /tmp/hypr-result ]]
[[ -z ${WAYLAND_DISPLAY:-} && -z ${DBUS_SESSION_BUS_ADDRESS:-} ]]
grep -q '^CapEff:[[:space:]]*0000000000000000$' /proc/self/status
cd /tmp/hypr-candidate;sha256sum -c SHA256SUMS >/tmp/hypr-result/hash-check.txt
expected=$(readlink -f /tmp/hypr-candidate/usr/lib/libaquamarine.so)
[[ $expected == /tmp/hypr-candidate/usr/lib/libaquamarine.so.* ]]
LD_LIBRARY_PATH=/tmp/hypr-candidate/usr/lib ldd /tmp/hypr-candidate/usr/bin/Hyprland >/tmp/hypr-result/ldd.txt
if grep -q 'not found' /tmp/hypr-result/ldd.txt; then exit 21;fi
resolved=$(awk '/libaquamarine.so.* => /{print $3}' /tmp/hypr-result/ldd.txt)
[[ -n $resolved && $(readlink -f "$resolved") == "$expected" ]]
# Never let a candidate library shadow KWin, hyprctl, application or desktop components.
export GALLIUM_DRIVER=llvmpipe QT_QPA_PLATFORM=wayland QT_QUICK_BACKEND=software
export DBUS_SESSION_BUS_ADDRESS=unix:path=$XDG_RUNTIME_DIR/omarchy-bus
bus=$(dbus-daemon --session --address="$DBUS_SESSION_BUS_ADDRESS" --fork --print-pid)
clean(){
 shopt -s nullglob
 logs=("$XDG_RUNTIME_DIR"/hypr/*/hyprland.log)
 if [[ ${#logs[@]} == 1 ]];then cp "${logs[0]}" /tmp/hypr-result/hypr-internal.log || :;fi
 for name in spid qpid app child parent bus; do local pid=${!name:-};[[ -z $pid ]] || kill "$pid" 2>/dev/null || :;done;wait 2>/dev/null || :; }
trap clean EXIT
vw=540;vh=960;initial=()
if [[ -e /tmp/hypr-qa/mobile-size-500 || -e /tmp/hypr-qa/mobile-size-rodin ]];then
 [[ ${RODIN_OMARCHY_SHELL_QA:-} == 1 && ! -e /tmp/hypr-qa/parent-fit-enable && ! -e /tmp/hypr-qa/child-screencopy-enable ]]
 grep -q '^hyprland_binary_run=52890187492$' /tmp/hypr-candidate/sources.txt
 vw=500;vh=1112
 if [[ -e /tmp/hypr-qa/mobile-size-rodin ]];then vw=390;vh=868;fi
 initial=(RODIN_NESTED_SIZE="${vw}x${vh}")
fi
QT_QPA_PLATFORM=offscreen kwin_wayland --virtual --socket rodin-omarchy-qml --width "$vw" --height "$vh" --output-count 1 --no-lockscreen --no-global-shortcuts >/tmp/hypr-result/parent.log 2>&1 & parent=$!
for i in {1..40};do [[ -S $XDG_RUNTIME_DIR/rodin-omarchy-qml ]] && break;kill -0 "$parent";sleep .25;done
test -S "$XDG_RUNTIME_DIR/rodin-omarchy-qml"
mkdir -p "$HOME/.config/hypr"
cat >"$HOME/.config/hypr/hyprland.lua" <<'LUA'
hl.monitor({output = "",mode = "preferred",position = "auto",scale = 1})
hl.config({animations={enabled=false},decoration={blur={enabled=false}},cursor={no_hardware_cursors=1},debug={enable_stdout_logs=true}})
LUA
if [[ -r /tmp/hypr-qa/profile/rodin.lua ]];then cat /tmp/hypr-qa/profile/rodin.lua >> "$HOME/.config/hypr/hyprland.lua";fi
if [[ ${RODIN_OMARCHY_SHELL_QA:-} == 1 ]]; then
 if [[ -z ${initial[*]} ]];then
  sed -i 's/mode = "preferred"/mode = "540x960@60"/' "$HOME/.config/hypr/hyprland.lua"
 fi
fi
env "${initial[@]}" WAYLAND_DISPLAY=rodin-omarchy-qml RODIN_NESTED_LINEAR=1 HYPRLAND_NO_CRASHREPORTER=1 \
 HYPRLAND_NO_SD_TARGET=1 HYPRLAND_NO_SD_NOTIFY=1 HYPRLAND_NO_SD_VARS=1 \
 LD_LIBRARY_PATH=/tmp/hypr-candidate/usr/lib /tmp/hypr-candidate/usr/bin/Hyprland -c "$HOME/.config/hypr/hyprland.lua" >/tmp/hypr-result/hyprland.log 2>&1 & child=$!
# Parent socket is named explicitly. Child auto-names its own Wayland socket.
shopt -s nullglob
for i in {1..72};do
 kill -0 "$child" || { wait "$child";exit 22; }
 outputs=("$XDG_RUNTIME_DIR"/wayland-[0-9]*)
 childsocket=
 for f in "${outputs[@]}";do [[ ! -S $f ]] || { childsocket=${f##*/};break; };done
 [[ -n $childsocket ]] && break
 sleep .25
done
[[ -n $childsocket && $childsocket != rodin-omarchy-qml ]]
export WAYLAND_DISPLAY=$childsocket
dirs=("$XDG_RUNTIME_DIR"/hypr/*)
[[ ${#dirs[@]} == 1 && -d ${dirs[0]} ]]
export HYPRLAND_INSTANCE_SIGNATURE=${dirs[0]##*/}
for i in {1..96};do
 kill -0 "$child" || { wait "$child";exit 22; }
 if [[ -S "$XDG_RUNTIME_DIR/hypr/$HYPRLAND_INSTANCE_SIGNATURE/.socket.sock" ]] && hyprctl -j monitors >/tmp/hypr-result/outputs.json 2>&1 && python3 -c 'import json; assert isinstance(json.load(open("/tmp/hypr-result/outputs.json")),list)' 2>/dev/null;then break;fi
 sleep .25
done
python3 -c 'import json; x=json.load(open("/tmp/hypr-result/outputs.json"));assert len(x)==1 and x[0]["width"]>0 and x[0]["height"]>0 and not x[0].get("disabled",False)'
if [[ ${RODIN_OMARCHY_SHELL_QA:-} == 1 ]];then
 python3 -c 'import json,sys; x=json.load(open("/tmp/hypr-result/outputs.json"))[0];assert (x["width"],x["height"])==tuple(map(int,sys.argv[1:]))' "$vw" "$vh"
 if [[ -r /tmp/hypr-qa/parent-fit.js && -e /tmp/hypr-qa/parent-fit-enable ]];then
  sid=$(busctl --address="$DBUS_SESSION_BUS_ADDRESS" call org.kde.KWin /Scripting org.kde.kwin.Scripting loadScript ss /tmp/hypr-qa/parent-fit.js rodin-qa-parent-fit | awk '{print $2}')
  if [[ $sid =~ ^[0-9]+$ ]];then
   busctl --address="$DBUS_SESSION_BUS_ADDRESS" call org.kde.KWin "/Scripting/Script$sid" org.kde.kwin.Script run > /tmp/hypr-result/parent-fit.txt
  fi
  sleep 1
  hyprctl -j monitors >/tmp/hypr-result/outputs.json
  python3 -c 'import json,sys; x=json.load(open("/tmp/hypr-result/outputs.json"))[0];assert (x["width"],x["height"])==tuple(map(int,sys.argv[1:]))' "$vw" "$vh"
 fi
 source /tmp/hypr-qa/mobile-proof.sh
 exit 0
fi
# Real Wayland application; disposable Home and no existing session credentials.
mkdir -p "$HOME/Documents/Rodin-native-Hyprland"
QT_QUICK_BACKEND=software dolphin --new-window "$HOME/Documents" >/tmp/hypr-result/files.log 2>&1 & app=$!
for i in {1..48};do
 kill -0 "$child";hyprctl -j clients >/tmp/hypr-result/clients.json
 if python3 -c 'import json; a=json.load(open("/tmp/hypr-result/clients.json"));assert any(x.get("mapped") and "dolphin" in x.get("class","").lower() for x in a)' 2>/dev/null;then break;fi
 sleep .25
done
python3 -c 'import json; a=json.load(open("/tmp/hypr-result/clients.json"));assert any(x.get("mapped") and "dolphin" in x.get("class","").lower() for x in a)'
# Capture is from the sole output on our private KWin bus, NOT DSI / Umbriel.
python3 /tmp/hypr-qa/capture-v0.py "$XDG_RUNTIME_DIR" hyprland-native-files.png
cp "$XDG_RUNTIME_DIR"/hyprland-native-files.{json,png} /tmp/hypr-result/
printf 'genuine Hyprland + mapped Dolphin; inspect capture before claiming visual PASS\n'
