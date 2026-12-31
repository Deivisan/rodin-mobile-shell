#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Inside a disposable aarch64 Tumbleweed CI container only, never on the phone.
set -euo pipefail
[[ $(uname -m) == aarch64 && -n ${GITHUB_ACTIONS:-} && ! -d /proc/device-tree ]] || { echo 'CI_ARM64_ONLY'; exit 2; }
export LC_ALL=C
src="$PWD" p="$PWD/packaging/glacier-rodin"
# Official image already trusts the distribution's own keys. Import just Nemo's pinned key.
rpm --import "$p/obs-project.asc"
base=https://download.opensuse.org/repositories/devel:/NemoMobile/openSUSE_Tumbleweed
zypper -n addrepo --refresh --gpgcheck "$base" nemo-rodin-ci
zypper -n refresh
# BusyBox substitutes omit options expected by gettext and RPM helpers.
zypper -n install --no-recommends --force-resolution diffutils
zypper -n install --no-recommends git tar gzip gcc-c++ cmake ninja binutils patch curl 'pkgconfig(gio-unix-2.0)'
zypper -n source-install -d lipstick-glacier-home
# Use snapshot deps as reported by the signed repository, do not invent stubs.
artifact="$src/dist/glacier-rodin"; mkdir -p "$artifact"
rpm -qa --qf '%{NAME} %{EPOCHNUM}:%{VERSION}-%{RELEASE} %{ARCH}\n' | sort > "$artifact/ci-packages.txt"
pin=d155aeaefae6724adc5818a5560adfaf3af5b6fe
git init /tmp/glacier-src
git -C /tmp/glacier-src fetch -q --depth=1 https://github.com/nemomobile-ux/glacier-home.git "$pin"
git -C /tmp/glacier-src checkout -q --detach FETCH_HEAD
cd /tmp/glacier-src
test "$(git rev-parse HEAD)" = "$pin"
# Shared patch order (QA receipt below). The shared UI selector must follow both launcher and status patches.
for patch in \
  "$p/host-status/glacier-2.1-rodin-host-status.patch" \
  "$p/glacier-2.1-rodin-panel.patch" \
  "$p/glacier-2.1-rodin-cards.patch" \
  "$p/launcher/glacier-2.1-rodin-first-run.patch" \
  "$p/glacier-2.1-rodin-ui-profile.patch" \
  "$p/glacier-2.1-rodin-safe-close.patch"; do
    git apply --check "$patch"
    git apply "$patch"
done
cmake -S . -B /tmp/glacier-build -G Ninja -DCMAKE_BUILD_TYPE=Release -DUSE_SYSTEMD=OFF -DBUILD_TESTS=OFF -DUSE_GEOCLUE2=ON
cmake --build /tmp/glacier-build --parallel 4
DESTDIR=/tmp/glacier-install cmake --install /tmp/glacier-build
readelf -h /tmp/glacier-install/usr/bin/lipstick | grep -F AArch64
readelf -d /tmp/glacier-install/usr/bin/lipstick > "$artifact/elf-needed.txt"
grep -q liblipstick-qt6 "$artifact/elf-needed.txt"
test -f /tmp/glacier-install/usr/share/glacier-home/qml/RodinPanel.js
test -f /tmp/glacier-install/usr/share/glacier-home/qml/appswitcher/RodinOverviewCard.qml
test -f /tmp/glacier-install/usr/share/glacier-home/qml/statusbar/RodinHostReadout.qml
# No global service files, machine profiles, obex, systemd, dconf or MCE writes.
(
  cd /tmp/glacier-install
  find usr/bin usr/share/glacier-home -type f -print0
  find usr/lib* -name '*glacier*' \( -type f -o -type l \) -print0
) | sort -zu | tar --null --verbatim-files-from --no-recursion --numeric-owner --owner=0 --group=0 \
  --mtime=@1735689600 -C /tmp/glacier-install -czf "$artifact/glacier-rodin-2.1-aarch64.tar.gz" -T -
cp COPYING.BSD COPYING.MIT "$artifact/"
sha256sum "$artifact/glacier-rodin-2.1-aarch64.tar.gz" | sed 's|  .*/|  |' > "$artifact/SHA256SUMS"
