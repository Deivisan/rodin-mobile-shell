#!/bin/sh
# Read-only. No device opens, host identifiers, IPs, logs or command lines.
set -eu
model=$(tr -d '\000' </sys/firmware/devicetree/base/model)
compatible=$(tr '\000' '\n' </sys/firmware/devicetree/base/compatible)
case "$model $compatible" in *[Rr]odin*|*[mM][tT]6899*) :;; *) echo wrong_target; exit 3;; esac
rel=$(uname -r)
case "$rel" in 6.6.166*-rodin-arch1) :;;*) echo wrong_kernel; exit 3;;esac
printf 'target=rodin-board-compatible\nrelease=%s\narch=%s\n' "$rel" "$(uname -m)"
printf 'identity_rodin_dt=%s\n' "$(echo "$model $compatible" | grep -iq rodin && echo yes || echo soc-only)"
for p in waydroid lxc-start lxc-info lxc-attach systemd-run python3 unshare losetup ip mount; do
 v=absent; command -v "$p" >/dev/null 2>&1 && v=present; printf 'tool_%s=%s\n' "$p" "$v"; done
for n in mnt net ipc uts pid cgroup user; do test -e "/proc/self/ns/$n" && echo "ns_$n=present" || echo "ns_$n=absent"; done
for n in binder overlay ext4 cgroup2; do awk -v n="$n" '$NF==n {ok=1} END{print "filesystem_" n "=" (ok?"registered":"absent")}' /proc/filesystems; done
printf 'cgroup_mode=%s\n' "$(stat -fc %T /sys/fs/cgroup)"
printf 'root_cgroup_controllers=%s\n' "$(cat /sys/fs/cgroup/cgroup.controllers 2>/dev/null || echo unavailable)"
for n in binder hwbinder vndbinder binderfs/binder-control loop-control dri/renderD128; do
 [ -c "/dev/$n" ] && v=present || v=absent; printf 'dev_%s=%s\n' "$n" "$v";done
for n in system.img vendor.img; do test -r "/var/lib/waydroid/images/$n" && v=present || v=absent; printf 'current_image_%s=%s\n' "$n" "$v"; done
printf 'free_root_kib=%s\n' "$(df -Pk / | awk 'NR==2{print $4}')"
grep '^MemAvailable:' /proc/meminfo
for f in /sys/class/thermal/thermal_zone*/type;do case "$(cat "$f")" in mtktsAP|soc_max) printf 'soc_%s_mC=%s\n' "$(cat "$f")" "$(cat "${f%/type}/temp")";;esac;done
for d in /sys/class/power_supply/*;do if [ -e "$d/temp" ] && [ "$(cat "$d/type")" = Battery ];then printf 'battery_%s_dC=%s\n' "${d##*/}" "$(cat "$d/temp")";fi;done
printf 'kconfig_sha256='; zcat /proc/config.gz | sha256sum | cut -d' ' -f1
