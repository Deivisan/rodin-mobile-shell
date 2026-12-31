#!/usr/bin/env bash
# On native Rodin only; caller owns hardware lease. Files are already in /run.
set -euo pipefail
here="$(dirname "$(realpath "$0")")"
[[ "$here" == /run/rodin-panvk-enum.* && -d "$here/prefix" && "$(uname -m)" == aarch64 ]]
[[ "$(tr -d '\0' </proc/device-tree/model)" == MT6899 && "$(cat /run/rodin-boot-tag)" == 015870cf3f8a4237 ]]
[[ "$(findmnt -n -o FSTYPE /run)" == tmpfs ]]
cd "$here"
sha256sum -c SHA256SUMS
declare socfile="" batfile=""
for z in /sys/class/thermal/thermal_zone*; do
    read -r t < "$z/type" || continue
    [[ "$t" != soc_max ]] || socfile="$z/temp"
    [[ "$t" != battery ]] || batfile="$z/temp"
done
read_thermal() {
    [[ -f "$socfile" && -f "$batfile" ]] && read -r soc <"$socfile" && read -r bat <"$batfile" &&
        [[ "$soc" =~ ^[0-9]+$ && "$bat" =~ ^[0-9]+$ ]] && ((soc>0 && bat>0 && soc<90000 && bat<39000))
}
read_thermal || { echo invalid_or_high_thermal; exit 40; }
((soc<50000)) || { echo warm_baseline; exit 41; }
printf 'start_thermal_mC soc=%s battery=%s\n' "$soc" "$bat"
t0=$(date +%s)
# The private /dev contains only standard pseudo-devices and /dev/mali0.
# /proc, /sys and installed /usr are read-only. No DRI, DMA heaps or display sockets.
box=(setpriv --reuid=65534 --regid=65534 --clear-groups
     bwrap --unshare-all --die-with-parent --new-session --clearenv
     --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib /lib64
     --dir /etc --ro-bind /etc/ld.so.cache /etc/ld.so.cache --proc /proc --remount-ro /proc
     --ro-bind /sys /sys --dev /dev --dev-bind /dev/mali0 /dev/mali0 --tmpfs /tmp
     --ro-bind "$here/prefix" /candidate --ro-bind "$here/rodin-enum-only" /probe
     --setenv HOME /tmp --setenv XDG_CACHE_HOME /tmp --setenv XDG_RUNTIME_DIR /tmp
     --setenv MESA_SHADER_CACHE_DISABLE true --setenv VK_LOADER_LAYERS_DISABLE '~implicit~'
     --setenv VK_DRIVER_FILES /candidate/panvk.json --setenv VK_LAYER_PATH /empty
     --setenv PAN_KMOD_RESTRICT_TO_BACKENDS kbase --setenv PANVK_KBASE_DEVICE /dev/mali0)
# Dry pass never opens the loader. Any sandbox failure aborts.
taskset -c 0 timeout -k 1 6 "${box[@]}" /probe --sandbox-only
setsid taskset -c 0 nice -n 15 timeout -k 1 8 "${box[@]}" /probe &
pid=$!
cleanup(){ kill -TERM -- "-$pid" 2>/dev/null || true; }
trap cleanup EXIT TERM INT HUP
while kill -0 "$pid" 2>/dev/null; do
    if ! read_thermal || ((soc>=55000)); then cleanup; echo thermal_abort; exit 42; fi
    printf 'thermal_mC soc=%s battery=%s\n' "$soc" "$bat"
    sleep .2
done
rc=0; wait "$pid" || rc=$?
trap - EXIT TERM INT HUP
read_thermal || { echo invalid_end_thermal; exit 43; }
printf 'end_thermal_mC soc=%s battery=%s\n' "$soc" "$bat"
faults=$(journalctl -k --since "@$t0" -o cat --no-pager | grep -ciE 'GPU fault|CS[_ ]FAULT|GPU.*reset|kernel panic|Oops:|TILE_RANGE' || true)
printf 'kernel_fault_markers_interval=%s\n' "$faults"
[[ "$faults" == 0 ]] || exit 44
exit "$rc"
