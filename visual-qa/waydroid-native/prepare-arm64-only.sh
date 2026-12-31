#!/bin/sh
# Builds the second capsule from official independent arm64-only OTA archives,
# reusing already verified tools rather than copying arm64 mixed userspace.
set -eu
: "${WORK:?Private staging dir for verified arm64_only}" "${SIGNED_LXC_DIR:?Directory of trusted, verified previous LXC capsule/work}"
cd "$WORK";umask 077
for spec in  'system system/lineage/waydroid_arm64_only lineage-20.0-20260927-VANILLA-waydroid_arm64_only-system.zip a7806741ea8ca5be917d0c66b031d97a60abb7a95031ca5b35c40620b6273ccd 890bb709c06c68e95f7d35809996f3142bac67db741fc824b5f8617b0f5c13dd'  'vendor vendor/waydroid_arm64_only lineage-20.0-20261022-MAINLINE-waydroid_arm64_only-vendor.zip b634f6376cd20accfa835a78381e16f076057f8ca9a538a17282f25af04b44cc 629befa189a36fc82d35723efcc00b01e01cfee08e9f3d09872c063855863ad1'
do
  # Known literal fields only.
  set -- $spec
  img=$1; rel=$2; file=$3; zipsha=$4; imgsha=$5
  if [ ! -f "$file" ]; then curl --proto '=https' --proto-redir '=https' -fLSs --retry 2 "https://downloads.sourceforge.net/project/waydroid/images/$rel/$file" -o "$file.part";echo "$zipsha  $file.part" | sha256sum -c -;mv "$file.part" "$file";fi
  echo "$zipsha  $file"|sha256sum -c -
  if [ ! -f "$img.img" ];then unzip -p "$file" "$img.img">"$img.img.part";mv "$img.img.part" "$img.img";fi
  echo "$imgsha  $img.img"|sha256sum -c -
done
debugfs -R 'dump /system/bin/init init64.elf' system.img
debugfs -R 'dump /system/lib64/bootstrap/libc.so libc64.so' system.img
printf '%s\n' '9f2795ad06ffd93c544ad5c9b41baf50147118dd6af9071ef72e8330ebcb0921  init64.elf' '6aa289f3b6042793ccacd873ce3724dcaae240943112eec126f7be654f01e6cc  libc64.so'|sha256sum -c -
# Reuse exact verified binaries from preceding capsule; never combine Android
# system/vendor versions with one another across product flavors.
mkdir -p capsule/images capsule/bin capsule/lib
ln -f system.img capsule/images/system.img
ln -f vendor.img capsule/images/vendor.img
for t in lxc-start lxc-attach lxc-info lxc-stop wd-probe; do cp -- "$SIGNED_LXC_DIR/capsule/bin/$t" capsule/bin/;done
cp -- "$SIGNED_LXC_DIR/capsule/lib/liblxc.so.1" capsule/lib/liblxc.so.1
nice -n 15 mkfs.erofs --workers=1 -zlz4 -C65536 -T 1798678500 --quiet -U 03f763b0-afad-4c43-ae34-ef1d64017b29 capsule.erofs capsule
fsck.erofs capsule.erofs
sha256sum capsule.erofs > capsule.erofs.sha256
