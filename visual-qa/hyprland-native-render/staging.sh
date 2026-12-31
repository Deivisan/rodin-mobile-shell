set -euo pipefail; umask 077
[[ "$(hostname)" == rodin-arch && $(uname -r) == 6.6.166-android15-8-maybe-dirty-rodin-arch1 && $(uname -m) == aarch64 ]]
tr '\0' '\n' </proc/device-tree/compatible|grep -qx 'mediatek,MT6899'
[[ $(findmnt -n -o FSTYPE /run) == tmpfs ]]
awk '/MemAvailable:/{exit !($2>2097152)}' /proc/meminfo
stage=$(mktemp -d /run/rodin-hypr-stage.XXXXXX); chmod 755 "$stage"
run=/run/rodin-hypr-proof.${stage##*.}
cleanup(){ case "$stage" in /run/rodin-hypr-stage.*) rm -rf -- "$stage";;esac
 case "$run" in /run/rodin-hypr-proof.*) [[ ! -e "$run" ]] || rm -rf -- "$run";;esac; }
trap cleanup EXIT
tar -xf - -C "$stage"
cd "$stage"; chmod -R a+rX "$stage/qa"
sha256sum -c bundle.sha256 >&2
mkdir -m755 candidate; tar --zstd --no-same-owner -xf omarchy-nested-aarch64.tar.zst -C candidate
chmod -R a+rX candidate
( cd candidate; sha256sum -c SHA256SUMS >&2 )
rc=0; /usr/bin/bash "$stage/qa/supervise.sh" "$stage" >&2 || rc=$?
# Stream evidence only and keep all test HOME/runtime contents private.
printf '%s\n' "$rc" > supervisor-rc.txt
if [[ ! -e unit.txt ]]; then printf 'supervisor aborted before unit result\n' > unit.txt;fi
shopt -s nullglob
data=(supervisor-rc.txt unit.txt)
for name in thermal.jsonl thermal-stop unit-log.txt hash-check.txt ldd.txt parent.log hyprland.log hypr-internal.log outputs.json clients.json files.log hyprland-native-files.png hyprland-native-files.json mobile-home.png mobile-home.json mobile-drawer.png mobile-drawer.json mobile-settings.png mobile-settings.json mobile-home-state.json mobile-drawer-state.json settings-state.json mobile-clients.json mobile-layers.json qml.log settings.log parent-fit.txt mobile-home-grim.log mobile-drawer-grim.log mobile-settings-grim.log theme-dark.json wallpaper.json home-layout-receipt.json readout.json;do [[ ! -f "$name" ]]||data+=("$name");done
tar -cf - "${data[@]}"
