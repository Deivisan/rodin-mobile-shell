#!/bin/sh
# Invoked via a transient delegated unit with PrivateMounts/Private{Network,IPC,Tmp}.
set -eu
umask 077
case "$(uname -r)" in 6.6.166-*-rodin-arch1) ;; *) echo wrong-kernel; exit 3;; esac
[ "$(stat -Lc %i /proc/1/ns/net)" != "$(stat -Lc %i /proc/self/ns/net)" ] || exit 3
z=$(grep -lx soc_max /sys/class/thermal/thermal_zone*/type)
t=$(cat "${z%/type}/temp"); b=$(cat /sys/class/power_supply/bms/temp)
[ "$b" -gt 100 ] && [ "$b" -lt 390 ] && [ "$t" -gt 1000 ] && [ "$t" -lt 90000 ] || { echo temperature-blocked; exit 3; }
base=$(mktemp -d /tmp/wd-lxc.XXXXXXXX)
trap 'rm -rf -- "$base"' EXIT
cd "$base"
# Archive is locally constructed from the pinned signed ARM64 LXC package and
# our compiled mini-init (not arbitrary external tar).
tar -xf - --no-same-owner
export LD_LIBRARY_PATH="$base/libs"
export XDG_RUNTIME_DIR="$base/xdg"
mkdir -m700 -p "$XDG_RUNTIME_DIR" "$base/containers/probe" "$base/guest/proc" "$base/guest/dev" "$base/mp"
echo "lxc_version=$(bin/lxc-start --version)"
file=./containers/probe/config
cat > "$file" <<EOF
lxc.uts.name = wd-native-probe
lxc.arch = aarch64
lxc.rootfs.path = dir:$base/guest
lxc.rootfs.mount = $base/mp
lxc.net.0.type = empty
lxc.mount.entry = proc proc proc ro,nosuid,nodev,noexec 0 0
lxc.autodev = 0
lxc.tty.max = 0
lxc.pty.max = 0
lxc.console.path = none
lxc.no_new_privs = 1
lxc.cap.drop = sys_module sys_time sys_rawio sys_boot net_admin sys_ptrace
lxc.cgroup2.devices.deny = a
lxc.init.cmd = /init
EOF
set +e
bin/lxc-start -P "$base/containers" -n probe -F -l WARN -o "$base/lxc.log" > "$base/stderr.log" 2>&1
rc=$?
set -e
if [ "$rc" != 0 ] || [ ! -s "$base/guest/proof" ]; then
  echo "lxc_process=FAIL rc=$rc"; grep -i -E 'error|warn|fail|denied|permitted|find' "$base/lxc.log" "$base/stderr.log" | cut -c1-420 | tail -18 || true; exit 1
fi
cat "$base/guest/proof"
echo lxc_process=PASS
