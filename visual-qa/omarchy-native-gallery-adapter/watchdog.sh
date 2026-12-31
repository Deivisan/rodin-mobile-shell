#!/usr/bin/bash
# Test-only supervisory cap chosen by user. Does not modify any kernel thermal setting.
set -euo pipefail
umask 077
base=/home/rodin/.local/share/rodin-mobile-lab/omarchy-mobile-native1
[[ $(id -u) == 0 && $(uname -m) == aarch64 ]]
mode=${1:?}
[[ $mode == gallery3 ]]
unit="rodin-omarchy-native-$mode-20261231.service"
log="$base/thermal-$mode.jsonl"
[[ ! -e "$log" ]]
sample(){
  local z tag
  soc= bat=
  for z in /sys/class/thermal/thermal_zone*; do
    read -r tag < "$z/type" || continue
    case "$tag" in soc_max) read -r soc < "$z/temp";; battery) read -r bat < "$z/temp";; esac
  done
  [[ $soc =~ ^[0-9]+$ && $bat =~ ^[0-9]+$ ]] && (( soc>0 && soc<120000 && bat>0 && bat<120000 ))
}
sample; ((soc<90000 && bat<39000))
# Successful staging is separate; graphics unit owns only this run tree.
systemd-run --quiet --unit="$unit" --property=CPUQuota=50% --property=AllowedCPUs=3 --property=MemoryMax=2500M \
  --property=RuntimeMaxSec=475s --property=TimeoutStopSec=5s --property=KillMode=control-group --property=Nice=19 \
  /usr/bin/unshare --mount --propagation private "$base/qa3/mount-session.sh" "$mode"
cleanup() { systemctl stop "$unit" 2>/dev/null || true; }
trap cleanup EXIT TERM INT HUP
previous=$soc; rising=0; rise_start=$soc
# Observe a genuinely sustained rise only, not a single noisy sample. Operational stop,
# NOT a new thermal policy: user ceiling remains 90C, battery remains existing 39C gate.
while systemctl is-active --quiet "$unit"; do
 if ! sample; then printf '{"event":"invalid_thermal"}\n' >>"$log"; exit 9; fi
 printf '{"soc_max":%s,"battery":%s,"ts":"%s"}\n' "$soc" "$bat" "$(date -u +%FT%TZ)" >>"$log"
 if ((soc>=90000 || bat>=39000)); then printf '{"event":"thermal_stop"}\n' >>"$log"; exit 9; fi
 if ((soc>previous)); then ((rising+=1)); else rising=0; rise_start=$soc; fi
 if ((rising>=4 && soc-rise_start>=20000)); then printf '{"event":"sustained_rapid_rise"}\n' >>"$log"; exit 9; fi
 previous=$soc
 sleep 2
done
systemctl show "$unit" -p ActiveState -p Result -p ExecMainStatus -p MemoryPeak
rc=$(systemctl show "$unit" -p ExecMainStatus --value); [[ $rc =~ ^[0-9]+$ ]]; exit "$rc"
