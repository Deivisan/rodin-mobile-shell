#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Opt-in only, in a fresh ARM64 Debian forky CI container with signed deb/deb-src.
set -euo pipefail
[[ $(uname -m) == aarch64 && -n ${GITHUB_ACTIONS:-} && ${RODIN_LOMIRI_DISPOSABLE_CI:-} == 1 && ! -d /proc/device-tree && $(id -u) == 0 ]] || { echo "DISPOSABLE_FORKY_ARM64_CI_ONLY"; exit 2; }
. /etc/os-release
[[ $ID == debian && $VERSION_CODENAME == forky ]] || exit 2
export DEBIAN_FRONTEND=noninteractive LC_ALL=C
ver=0.6.2-3
p="$PWD/packaging/lomiri-rodin"
out="$PWD/dist/lomiri-rodin"; mkdir -p "$out"
apt-get update
apt-get install --no-install-recommends -y dpkg-dev build-essential binutils patch
# Debian signed packaging adapts QtMir to current Mir; don't mix Ubuntu Touch's HAL.
apt-get build-dep --no-install-recommends -y "lomiri=$ver"
b=$(mktemp -d)
cd "$b"
apt-get source --download-only "lomiri=$ver"
sha256sum -c <<'SHA256'
5be4e19a076139740931af9e9983cffa08586d05fb5b808cd36b978ccce1c6af  lomiri_0.6.2-3.dsc
9725d00abb1d88fb371b8b984895ec2003f370bbb0eaa71adf23b45cabf3212a  lomiri_0.6.2.orig.tar.xz
a97ffb428eda868a183b6580dd26c8ba54bc6b407de24fd09ec6a09156608854  lomiri_0.6.2-3.debian.tar.xz
SHA256
sha256sum ./*.dsc ./*.tar.* > "$out/source-sha256.txt"
dsc=(lomiri_*.dsc)
[[ ${#dsc[@]} == 1 ]] || exit 1
dpkg-source -x "${dsc[0]}" source
cd source
test "$(dpkg-parsechangelog --show-field Version)" = "$ver"
patch --dry-run -p1 < "$p/lomiri-0.6.2-cutouts-properties.patch"
cp "$p/lomiri-0.6.2-cutouts-properties.patch" debian/patches/rodin-cutouts-properties.patch
printf '%s\n' rodin-cutouts-properties.patch >> debian/patches/series
dpkg-source --before-build .
sed -i '1s/(0\.6\.2-3)/(0.6.2-3+rodin1)/' debian/changelog
test "$(dpkg-parsechangelog --show-field Version)" = 0.6.2-3+rodin1
# CI packaging build only. A native run on Rodin remains independent.
dpkg-buildpackage -us -uc -b
cd ..
for file in ./*.deb; do
    if [[ $(dpkg-deb -f "$file" Package) == lomiri ]]; then
        dpkg-deb -x "$file" extracted
        readelf -h extracted/usr/bin/lomiri | grep -F AArch64
        readelf -d extracted/usr/bin/lomiri > "$out/elf-needed.txt"
        grep -Fq libqtmirserver.so.2 "$out/elf-needed.txt"
        grep -Fq libQt5Quick.so.5 "$out/elf-needed.txt"
    fi
    cp -- "$file" "$out/"
done
test -s "$out/elf-needed.txt"
dpkg-query -W -f='${binary:Package} ${Version}\n' | sort > "$out/build-deps.txt"
(cd "$out"; sha256sum ./*.deb > SHA256SUMS)
# Output is Debian candidate packages for a private runtime, never dpkg -i on Arch.
