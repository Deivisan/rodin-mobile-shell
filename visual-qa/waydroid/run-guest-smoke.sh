#!/usr/bin/env bash
# Reuse an existing trusted ARM64 virt kernel and a static ARM64 BusyBox.
# All mounts/ioctls run in the no-disk/no-network guest, not on the host.
set -euo pipefail
[[ $# -eq 2 && -f $1 && -f $2 ]] || { echo "usage: $0 VIRT_IMAGE STATIC_AARCH64_BUSYBOX" >&2; exit 2; }
src=$(cd -- "$(dirname -- "$0")" && pwd)
image=$(realpath -- "$1")
busybox=$(realpath -- "$2")
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
root=$work/root
mkdir -p "$root"/{bin,binder,dev,proc,sys}
cp -- "$busybox" "$root/bin/busybox"
"${CC_AARCH64:-aarch64-linux-gnu-gcc}" -O2 -Wall -Wextra -Werror -static \
    "$src/binder-smoke.c" -o "$root/bin/binder-smoke"
ln -s busybox "$root/bin/sh"
cat > "$root/init" <<'INIT'
#!/bin/sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
if /bin/busybox mount -t binder binder /binder &&
   /bin/binder-smoke &&
   /bin/busybox umount /binder; then
    echo "WAYDROID_GUEST_UAPI=PASS"
else
    echo "WAYDROID_GUEST_UAPI=FAIL"
fi
/bin/busybox sync
/bin/busybox poweroff -f
exec /bin/busybox sleep 30
INIT
chmod 0755 "$root/init"
(cd "$root"; find . -print0 | LC_ALL=C sort -z | cpio --null -o -H newc --quiet) > "$work/initramfs.cpio"
echo "kernel_sha256=$(sha256sum -- "$image" | cut -d" " -f1)"
echo "busybox_sha256=$(sha256sum -- "$busybox" | cut -d" " -f1)"
timeout 75 nice -n 10 qemu-system-aarch64 -machine virt,accel=tcg -cpu cortex-a72 \
    -smp 1 -m 512M -nographic -no-reboot -nic none \
    -kernel "$image" -initrd "$work/initramfs.cpio" -append "console=ttyAMA0 quiet rdinit=/init" > "$work/serial.log" 2>&1 || rc=$?
grep -E "^(waydroid-guest |WAYDROID_GUEST_UAPI=)" "$work/serial.log" | tr -d "\r" || :
if [[ ${rc:-0} != 0 ]] || ! grep -q "^WAYDROID_GUEST_UAPI=PASS" "$work/serial.log"; then
    tail -40 "$work/serial.log" >&2
    exit 1
fi
