#!/usr/bin/env bash
# Executed by control.sh after the dedicated Phoc output shows HEADLESS-1.
set -euo pipefail
r=/phosh-results
pointer=/phosh-bench/phosh-pointer
save() { sleep 1; grim -o HEADLESS-1 "$r/$1.png"; }
find /dev -maxdepth 2 -name 'mali*' -o -name 'card[0-9]*' -o -name 'renderD*' > "$r/contained-device-nodes.txt"
[[ ! -s "$r/contained-device-nodes.txt" ]]
wayland-info > "$r/wayland-info.txt"
grep -q 'HEADLESS-1' "$r/wayland-info.txt"
grep -q 'zwlr_screencopy_manager_v1' "$r/wayland-info.txt"
save home-initial
# Full size snapshot = 1080x2400; virtual pointer accepts proportional physical coordinates.
# Starting taps are calibrated against independently inspected images afterward.
"$pointer" 1080 2400 540 30
save quick-controls-candidate
"$pointer" 1080 2400 540 30
sleep 1
phosh-mobile-settings > "$r/mobile-settings.log" 2>&1 &
sleep 4
save mobile-settings-candidate
nautilus --new-window "$HOME/Documents" > "$r/nautilus.log" 2>&1 &
sleep 4
save files-candidate
foot -T 'Rodin • Terminal' bash -c 'printf "\033[1;36mRodin · Arch Linux ARM\033[0m\n\n"; uname -m; cd ~/Documents; ls -1; exec bash --noprofile --norc' > "$r/foot.log" 2>&1 &
sleep 4
save terminal-candidate
"$pointer" 1080 2400 540 2370
save overview-candidate
# Capture is read-only; keep apps until observed in dedicated lab session.
sleep 10
