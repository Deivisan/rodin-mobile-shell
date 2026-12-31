#!/usr/bin/env bash
# Run only in a NEW private mount namespace as root on the verified Rodin.
# Input: one checksum-pinned local EROFS stream on stdin; size bound enforced.
# This is a loader test, not a deployment; no hardware/host services exposed to the binary.
set -euo pipefail
test "$#" = 2 && [[ "$1" =~ ^[0-9a-f]{64}$ && "$2" =~ ^[0-9]+$ ]] && (( 0 < $2 && $2 < 100000000 ))
test "$(uname -m)" = aarch64
case "$(uname -r)" in 6.6.166*rodin*) ;; *) exit 2;; esac
tr '\0' '\n' </proc/device-tree/compatible | grep -Fxq 'mediatek,MT6899'
test "$(readlink /proc/1/ns/mnt)" != "$(readlink /proc/self/ns/mnt)"
test "$(findmnt -no PROPAGATION /)" = private
test "$(findmnt -no FSTYPE -T /tmp)" = tmpfs
d=$(mktemp -d /tmp/sf-link-lab.XXXXXXXX);mkdir "$d/m"; mounted=0
cleanup() {
    if (( mounted )); then umount "$d/m" || { echo "Cleanup: mount failed to release" >&2; return 1; }; fi
    rm -f -- "$d/image";rmdir "$d/m" "$d"
}
trap cleanup EXIT
sample() {
  local p t v; v=''
  for p in /sys/class/thermal/thermal_zone*; do
    read -r t < "$p/type"; if [[ "$t" = soc_max ]]; then read -r v < "$p/temp"; break; fi
  done
  local b; read -r b </sys/class/power_supply/bms/temp
  [[ "$b" =~ ^[0-9]+$ && "$v" =~ ^[0-9]+$ ]] && (( b>0 && b<430 && v>0 && v<85000 )) || return 1
  printf 'thermal sample soc_mC=%s bms_dC=%s\n' "$v" "$b"
}
sample
head -c "$(("$2"+1))" > "$d/image"
test "$(stat -c %s "$d/image")" = "$2"
printf '%s  %s\n' "$1" "$d/image" | sha256sum -c --status
sample
mount -t erofs -o loop,ro,nosuid,nodev "$d/image" "$d/m"; mounted=1
chmod 711 "$d"
s=(runuser -u rodin -- bwrap --unshare-all --die-with-parent --new-session --clearenv --ro-bind "$d/m" /sf --proc /proc --chdir /sf --)
l=(/sf/lib/ld-linux-aarch64.so.1 --inhibit-cache --library-path /sf/lib)
printf 'kernel=%s machine=%s\n' "$(uname -r)" "$(uname -m)"
links=$("${s[@]}" "${l[@]}" --list /sf/simplecompositor)
if grep -q 'not found' <<<"$links" || grep -E '=> /' <<<"$links" | grep -qv '=> /sf/lib/';then exit 6;fi
printf 'simplecompositor ELF: %s resolved loader entries (includes synthetic vDSO)\n' "$(wc -l <<<"$links")"
timeout -k 1 8 "${s[@]}" "${l[@]}" /sf/probe
sample
