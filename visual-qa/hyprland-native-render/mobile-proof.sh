# Sourced by session-gate.sh only in the already validated Hyprland child.
# The prior Omarchy gallery's QML + read-only hardware adapter is reused, NOT KWin Tile.js.
lab=/tmp/omarchy-lab
result=/tmp/hypr-result
test -d "$lab/qml"; test -d "$lab/settings"
mkdir -p "$HOME/.local/bin" "$HOME/.local/share/omarchy-mobile" "$HOME/.config/omarchy-mobile" "$HOME/Documents"
cp -a "$lab/seed/bin/." "$HOME/.local/bin/"
cp -a "$lab/seed/themes" "$lab/seed/widgets" "$HOME/.local/share/omarchy-mobile/"
export PATH="$HOME/.local/bin:$PATH" QML_IMPORT_PATH="$lab/modules"
python3 "$lab/seed/home_layout.py" >"$result/home-layout-receipt.json"
"$HOME/.local/bin/omarchy-mobile-theme" sync >"$result/theme-initial.json"
"$HOME/.local/bin/omarchy-mobile-theme" set tokyo-night >"$result/theme-dark.json"
"$HOME/.local/bin/omarchy-mobile-theme" background set 7-rodin-arch.png >"$result/wallpaper.json" || :
quickshell -p "$lab/qml" >"$result/qml.log" 2>&1 & qpid=$!
mobile(){ quickshell -p "$lab/qml" ipc call mobile "$@"; }
settings(){ quickshell -p "$lab/settings" ipc call settings "$@"; }
capture(){
 local step=$1
 if [[ -e /tmp/hypr-qa/child-screencopy-enable ]] && command -v grim >/dev/null 2>&1 && timeout -k 1 6 grim -o WAYLAND-1 "$result/$step.png" >"$result/$step-grim.log" 2>&1; then
  printf '{"source":"Hyprland child wl_screencopy","output":"WAYLAND-1"}\n' >"$result/$step.json"
 else
  test ! -e "$result/$step.png" || rm "$result/$step.png"
  python3 /tmp/hypr-qa/capture-v0.py "$XDG_RUNTIME_DIR" "$step.png"
  cp "$XDG_RUNTIME_DIR"/"$step".{json,png} "$result/"
 fi
}
ready=0
for i in {1..64};do
 kill -0 "$qpid" "$child" || exit 31
 if mobile inputState >"$result/mobile-home-state.json" 2>/dev/null;then ready=1;break;fi
 sleep .25
done
[[ $ready == 1 ]]
mobile dismiss >/dev/null; sleep 1
capture mobile-home
mobile apps >/dev/null; sleep .7
capture mobile-drawer
mobile qaGalleryState >"$result/mobile-drawer-state.json" || :
mobile dismiss >/dev/null
# Settings is a second QML program, rendered by the Hyprland instance, not a picture.
OMARCHY_MOBILE_SETTINGS_PANEL=home quickshell -p "$lab/settings" >"$result/settings.log" 2>&1 & spid=$!
ready=0
for i in {1..48};do
 kill -0 "$spid" "$child" || exit 32
 if settings panel >"$result/settings-ready.txt" 2>/dev/null;then ready=1;break;fi
 sleep .25
done
[[ $ready == 1 ]]
settings open appearance >/dev/null
# Session RPC responding before first rendered frame is not proof of visibility.
for i in {1..20}; do
 if hyprctl -j activewindow | python3 -c 'import json,sys;x=json.load(sys.stdin);assert x.get("mapped") and x.get("title")=="Settings"'; then break;fi
 sleep .2
done
sleep 1.6
settings qaState >"$result/settings-state.json"
capture mobile-settings
hyprctl -j clients >"$result/mobile-clients.json"
hyprctl -j layers >"$result/mobile-layers.json"
printf '%s\n' 'Omarchy QML on the actual Hyprland child; inspect screenshots and layer/client state.'
