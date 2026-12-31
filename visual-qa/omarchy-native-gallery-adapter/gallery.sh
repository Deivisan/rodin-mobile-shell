#!/usr/bin/bash
set -euo pipefail
umask 077; ulimit -c 0
lab=/tmp/omarchy-lab; result=/tmp/omarchy-result
mkdir -p "$HOME/.local/bin" "$HOME/.local/share/omarchy-mobile" "$HOME/.config/omarchy-mobile" "$HOME/Documents" "$HOME/Projects"
cp -a "$lab/seed/bin/." "$HOME/.local/bin/"
cp -a "$lab/seed/themes" "$lab/seed/widgets" "$HOME/.local/share/omarchy-mobile/"
python3 "$lab/seed/home_layout.py" >"$result/home-layout-receipt.json"
"$HOME/.local/bin/omarchy-mobile-theme" sync >"$result/theme-initial.json"
printf 'Rodin native virtual QA\nNo personal files.\n' >"$HOME/Documents/README.txt"
printf 'Arch Linux ARM\nKWin virtual compositor\n' >"$HOME/Projects/notes.txt"
export DBUS_SESSION_BUS_ADDRESS=unix:path=$XDG_RUNTIME_DIR/omarchy-bus
bus=$(dbus-daemon --session --address="$DBUS_SESSION_BUS_ADDRESS" --fork --print-pid)
cleanup(){ for p in "${dolphin_pid:-}" "${terminal_pid:-}" "${spid:-}" "${qpid:-}" "${cpid:-}" "$bus"; do [[ -z "$p" ]] || kill "$p" 2>/dev/null || true; done; wait 2>/dev/null || true; }
trap cleanup EXIT
QT_QPA_PLATFORM=offscreen kwin_wayland --virtual --socket rodin-omarchy-qml --width 540 --height 1200 --output-count 1 --no-lockscreen --no-global-shortcuts >"$result/kwin-qml.log" 2>&1 &
cpid=$!
for i in {1..100};do [[ -S "$XDG_RUNTIME_DIR/rodin-omarchy-qml" ]]&&break;sleep .2;done
test -S "$XDG_RUNTIME_DIR/rodin-omarchy-qml"; export WAYLAND_DISPLAY=rodin-omarchy-qml
quickshell -p "$lab/qml" >"$result/qml.log" 2>&1 & qpid=$!
mobile(){ quickshell -p "$lab/qml" ipc call mobile "$@"; }
settings(){ quickshell -p "$lab/settings" ipc call settings "$@"; }
for i in {1..100};do kill -0 "$qpid" || exit 13; if mobile inputState >"$result/home-state.json" 2>"$result/ipc-errors.log";then break;fi;sleep .25;done
grep -q '{' "$result/home-state.json"
touch "$result/ready"
start_settings(){
 if [[ -n ${spid:-} ]]&&kill -0 "$spid" 2>/dev/null;then return 0;fi
 OMARCHY_MOBILE_SETTINGS_PANEL=home quickshell -p "$lab/settings" >"$result/settings.log" 2>&1 & spid=$!
 for i in {1..60};do kill -0 "$spid" 2>/dev/null || return 1; if settings panel >"$result/settings-ready.txt" 2>/dev/null;then return 0;fi;sleep .25;done
 return 1
}
kwin_script(){
 id=$(busctl --address="$DBUS_SESSION_BUS_ADDRESS" call org.kde.KWin /Scripting org.kde.kwin.Scripting loadScript ss "$lab/Tile.js" rodin-omarchy-qa-tile | awk '{print $2}')
 [[ "$id" =~ ^[0-9]+$ ]]&&busctl --address="$DBUS_SESSION_BUS_ADDRESS" call org.kde.KWin "/Scripting/Script$id" org.kde.kwin.Script run
}
state(){
 mobile qaGalleryState || true
 if [[ -n ${spid:-} ]]&&kill -0 "$spid" 2>/dev/null;then settings qaState || true;fi
}
while kill -0 "$qpid" && kill -0 "$cpid"; do
 [[ ! -e "$result/exit" ]] || exit 0
 if [[ -f "$result/request" ]]&&read -r step <"$result/request";then
   rm "$result/request"; ok=0
   case "$step" in
   home) mobile dismiss;;
   drawer) mobile apps;;
   search-*) mobile search "${step#search-}";;
   home-edit) mobile dismiss; mobile qaHomeEdit true;;
   edit-done) mobile qaHomeSheet ''; mobile qaHomeEdit false;;
   edit-*) mobile qaHomeSheet "${step#edit-}";;
   shade) mobile dismiss; mobile controls;;
   detail-*) mobile detail "${step#detail-}";;
   notify)
      # A genuine notification through this isolated D-Bus; no external message.
      gdbus call --session --dest org.freedesktop.Notifications --object-path /org/freedesktop/Notifications --method org.freedesktop.Notifications.Notify 'Rodin QA' 0 '' 'Native session online' 'Isolated virtual notification test' '[]' '{}' 10000 >"$result/notify-id.txt";;
   notifications) mobile dismiss; mobile controls;;
   power-menu) mobile powerMenu;;
   power-close) mobile qaPowerClose;;
   theme-light) mobile dismiss; "$HOME/.local/bin/omarchy-mobile-theme" set catppuccin-latte >"$result/theme-light.json";;
   theme-dark) mobile dismiss; "$HOME/.local/bin/omarchy-mobile-theme" set tokyo-night >"$result/theme-dark.json";;
   wallpaper-arch) mobile dismiss; "$HOME/.local/bin/omarchy-mobile-theme" background set 7-rodin-arch.png >"$result/wallpaper-arch.json";;
   settings-*) mobile dismiss; if start_settings;then settings open "${step#settings-}";else ok=1;fi;;
   picker-*) settings qaPicker "${step#picker-}";;
   picker-close) settings qaClosePicker;;
   close-settings) [[ -z ${spid:-} ]]||kill "$spid" 2>/dev/null||true; spid='';;
   files) mobile dismiss; dolphin "$HOME/Documents" >"$result/dolphin.log" 2>&1 & dolphin_pid=$!;;
   terminal) mobile dismiss; rm -f -- "$result/terminal-uname.txt"; konsole -e /bin/bash -lc 'printf "Galeria virtual · sem prova de tela física\n"; if arch=$(uname -m) && release=$(uname -r); then printf "uname -m: %s\nuname -r: %s\n" "$arch" "$release" | tee /tmp/omarchy-result/terminal-uname.txt; fi; exec bash --noprofile --norc' >"$result/konsole.log" 2>&1 & terminal_pid=$!;;
   tile) kwin_script || ok=1;;
   lock-status) mobile lock; mobile lockState >"$result/lock-probe.json";;
   *) ok=1;;
   esac >"$result/$step-ipc.txt" 2>&1 || ok=1
   sleep 2
   state >"$result/$step-state.json" 2>&1 || true
   if [[ $step == terminal && ! -s $result/terminal-uname.txt ]]; then ok=1; fi
   printf '%s\n' "$ok" >"$result/$step-ready"
 fi
 sleep .2
done
