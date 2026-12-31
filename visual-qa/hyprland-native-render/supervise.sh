#!/usr/bin/env bash
# Invocation uses root, hardware lease, exact attested Rodin and a stage in tmpfs.
# Never install system libraries or interact with the physical display.
set -euo pipefail;umask 077
stage=$1
[[ $stage =~ ^/run/rodin-hypr-stage\.[A-Za-z0-9]+$ && -d "$stage/candidate" && -d "$stage/qa" ]]
[[ $(hostname) == rodin-arch && $(uname -r) == 6.6.166-android15-8-maybe-dirty-rodin-arch1 && $(uname -m) == aarch64 ]]
tr '\0' '\n' </proc/device-tree/compatible |grep -qx 'mediatek,MT6899'
sample(){
 soc= bat=
 local z name
 for z in /sys/class/thermal/thermal_zone*; do
  read -r name < "$z/type" || continue
  case "$name" in soc_max) read -r soc < "$z/temp";;battery) read -r bat < "$z/temp";;esac
 done
 [[ $soc =~ ^[0-9]+$ && $bat =~ ^[0-9]+$ ]]&&(( soc>0&&soc<120000&&bat>0&&bat<120000 )) || return 1
 printf '{"ts":"%s","soc_max":%s,"battery":%s}\n' "$(date -u +%FT%TZ)" "$soc" "$bat" >>"$stage/thermal.jsonl"
 ((soc<90000 && bat<39000))
}
sample
run=/run/rodin-hypr-proof.${stage##*.}; unit=rodin-hypr-proof-${stage##*.}
[[ ! -e $run ]]
cleanup(){ systemctl stop "$unit" 2>/dev/null||:; }
trap cleanup EXIT TERM INT HUP
systemd-run --quiet --unit="$unit" -p CPUQuota=50% -p AllowedCPUs=3 -p Nice=19 -p MemoryMax=1800M \
 -p RuntimeMaxSec=85s -p TimeoutStopSec=4s -p KillMode=control-group \
 /usr/bin/unshare --mount --propagation private /usr/bin/bash "$stage/qa/private-session.sh" "$stage/candidate" "$stage/qa" "$run"
previous=$soc; rising=0; start=$soc
while systemctl is-active --quiet "$unit"; do
 if ! sample; then echo 'thermal stop' >"$stage/thermal-stop"; cleanup; break; fi
 if ((soc>previous));then ((rising+=1));else rising=0;start=$soc;fi
 previous=$soc
 if ((rising>=4&&soc-start>=20000));then echo 'sustained rapid rise' >"$stage/thermal-stop";cleanup;break;fi
 sleep 2
done
systemctl show "$unit" -p ActiveState -p Result -p MainPID -p ExecMainStatus -p MemoryPeak >"$stage/unit.txt"
journalctl -u "$unit" -n 120 --output=cat --no-pager >"$stage/unit-log.txt"
if [[ -d "$run/result" ]]; then
 # A bounded allowlist, never the HOME or session bus.
 for n in hash-check.txt ldd.txt parent.log hyprland.log hypr-internal.log outputs.json clients.json files.log hyprland-native-files.png hyprland-native-files.json mobile-home.png mobile-home.json mobile-drawer.png mobile-drawer.json mobile-settings.png mobile-settings.json mobile-home-state.json mobile-drawer-state.json settings-state.json mobile-clients.json mobile-layers.json qml.log settings.log parent-fit.txt mobile-home-grim.log mobile-drawer-grim.log mobile-settings-grim.log theme-dark.json wallpaper.json home-layout-receipt.json readout.json; do
  [[ ! -f "$run/result/$n" ]]||cp -- "$run/result/$n" "$stage/"
 done
fi
# Return only generated evidence. Private mount namespace already ended with the unit.
cleanup
