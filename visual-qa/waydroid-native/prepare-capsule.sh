#!/bin/sh
# On the build PC. Use an existing private directory and a trusted ALARM keyring.
set -eu
: "${WORK:?Existing private staging directory needed}" "${ALARM_KEYRING:?Use trusted archlinuxarm.gpg from your known Arch ARM base}"
src=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
mkdir -p "$WORK"; cd "$WORK"; umask 077
fetch(){
  path=$1; name=$2; pin=$3
  if [ ! -f "$name" ]; then curl --proto '=https' --proto-redir '=https' -fLSs --retry 2 "$path" -o "$name.download"; echo "$pin  $name.download" | sha256sum -c -; mv -- "$name.download" "$name"; fi
  echo "$pin  $name" | sha256sum -c -
}
repo=https://downloads.sourceforge.net/project/waydroid/images
a=lineage-20.0-20260927-VANILLA-waydroid_arm64-system.zip
v=lineage-20.0-20261022-MAINLINE-waydroid_arm64-vendor.zip
l='lxc-1:7.0.0-3-aarch64.pkg.tar.xz'; m=https://ca.us.mirror.archlinuxarm.org/aarch64/extra
fetch "$repo/system/lineage/waydroid_arm64/$a" "$a" 5fb8179ed4455f45919c5a2bfbfdd1591619295994ad321217f03bb1dcfc53a7
fetch "$repo/vendor/waydroid_arm64/$v" "$v" 89d5fb9a5c977adcc9fc7755483d3762c397b9c8579524f9d1df052b51c83fb3
fetch "$m/$l" "$l" f21a847015ac8eb5a1908426cf322aec843125772517140c7fa2df752e015db8
curl --proto '=https' --proto-redir '=https' -fLSs "$m/$l.sig" -o "$l.sig"
if grep -aq 'BEGIN PGP PUBLIC KEY BLOCK' "$ALARM_KEYRING"; then
  gpg --batch --yes --dearmor -o "$PWD/verify-arm.gpg" "$ALARM_KEYRING"
else cp -- "$ALARM_KEYRING" "$PWD/verify-arm.gpg";fi
gpgv --status-fd 1 --keyring "$PWD/verify-arm.gpg" "$l.sig" "$l" > verified-lxc.gpgstatus
grep -q 'VALIDSIG 68B3537F39A313B3E574D06777193F152BDBE6A6 ' verified-lxc.gpgstatus
mkdir -p capsule/images capsule/bin capsule/lib signed-pkg
for img in system vendor; do
  if [ ! -f "capsule/images/$img.img" ]; then z=$a; [ "$img" = system ] || z=$v; unzip -p "$z" "$img.img" > "capsule/images/$img.img.part"; mv "capsule/images/$img.img.part" "capsule/images/$img.img";fi
done
echo 'ba4da2882999bc09a63eab5f2b02a77cdce13df0b72b98fea58a4d7ccb125f4d  capsule/images/system.img' | sha256sum -c -
echo '6dbf79ef655804c3f5d6eebbcac13108fe3bb8c2448bae4c04528a63920ff533  capsule/images/vendor.img' | sha256sum -c -
bsdtar -xf "$l" -C signed-pkg
for tool in lxc-start lxc-attach lxc-info lxc-stop;do cp "signed-pkg/usr/bin/$tool" capsule/bin/;done
cp -L signed-pkg/usr/lib/liblxc.so.1 capsule/lib/liblxc.so.1
aarch64-linux-gnu-gcc -static -Os -Wl,--build-id=none -s -o capsule/bin/wd-probe "$src/mini-init.c"
nice -n 15 mkfs.erofs --workers=1 -zlz4 -C65536 -T 1798678500 --quiet -U 7c7bc97d-02dc-4419-9344-1e2370e0f0ab capsule.erofs capsule
fsck.erofs capsule.erofs
sha256sum capsule.erofs > capsule.erofs.sha256
