#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# AArch64 OBS/Tumbleweed reference build only. Never run on the Rodin or developer PC.
set -euo pipefail
[[ $(uname -m) == aarch64 && -n ${GITHUB_ACTIONS:-} && ! -d /proc/device-tree ]] || { echo CI_ARM64_ONLY; exit 2; }
export LC_ALL=C SOURCE_DATE_EPOCH=1798675200
src=$(pwd -P)
p="$src/packaging/glacier-rodin"; tools="$p/runtime-ci"
artifact="$src/dist/glacier-rodin-reference"; mkdir -p "$artifact"
work=$(mktemp -d)
# Import only the already verified project key, retaining normal distribution GPG checks.
zypper -n install --no-recommends --force-resolution curl python3 coreutils diffutils
rpm --import "$p/obs-project.asc"
base=https://download.opensuse.org/repositories/devel:/NemoMobile/openSUSE_Tumbleweed
verify_index() {
    curl -fsSL --retry 2 --max-time 60 "$base/repodata/repomd.xml" -o "$work/repomd-live.xml"
    python3 "$tools/cohort.py" repomd "$work/repomd-live.xml"
}
verify_index
zypper -n addrepo --refresh --gpgcheck "$base" nemo-rodin-ci
zypper -n refresh
zypper -n install --no-recommends git tar gzip gcc-c++ cmake ninja binutils patch 'pkgconfig(gio-unix-2.0)'
# Real build deps of both OBS source packages, no fake pc files.
zypper -n source-install -d lipstick-qt6 lipstick-glacier-home
python3 "$tools/cohort.py" install-list > "$work/nemo-install.txt"
mapfile -t nemo_packages < "$work/nemo-install.txt"
zypper -n install --no-recommends --from nemo-rodin-ci "${nemo_packages[@]}"
verify_index
rpm -qa --qf '%{NAME} %{EPOCHNUM}:%{VERSION}-%{RELEASE} %{ARCH}\n' | sort > "$artifact/ci-packages.txt"
python3 "$tools/cohort.py" packages "$artifact/ci-packages.txt"
qmake=$(command -v qmake6 || command -v qmake)
[[ $("$qmake" -query QT_VERSION) == 6.12.1 ]]
[[ $("$qmake" -query QT_INSTALL_QML) == /usr/lib64/qt6/qml ]]
# Pin all native interfaces that the 1.8.0 compositor source requires.
required=(dbus-1 dsme_dbus_if keepalive libresourceqt6 libsystemd mlite6 mce mce-qt6
  nemodevicelock nemoconnectivity ngf-qt6 thermalmanager_dbus_if systemsettings-qt6 timed-qt6
  wayland-server usb_moded usb-moded-qt6 libpulse wayland-protocols contentaction6 connman-qt6 gio-unix-2.0)
for module in "${required[@]}"; do
    pkg-config --exists "$module"
    printf '%s=%s\n' "$module" "$(pkg-config --modversion "$module")"
done > "$artifact/pkgconfig-reference.txt"
cp "$tools/"{cohort-lock.json,observed-repomd.xml,observed-repomd.xml.asc} "$artifact/"
cp "$src/packaging/glacier-source-profile/SOURCE-SHA256SUMS" "$artifact/"
clone_pin() {
    local uri=$1 pin=$2 dest=$3
    git init -q "$dest"
    git -C "$dest" fetch -q --depth=1 "$uri" "$pin"
    git -C "$dest" checkout -q --detach FETCH_HEAD
    [[ $(git -C "$dest" rev-parse HEAD) == "$pin" ]]
}
lip_pin=fcaf60bf746854986d9dac29986620137dd2159f
home_pin=d155aeaefae6724adc5818a5560adfaf3af5b6fe
lip="$work/lipstick"; home="$work/glacier-home"
clone_pin https://github.com/nemomobile-ux/lipstick.git "$lip_pin" "$lip"
clone_pin https://github.com/nemomobile-ux/glacier-home.git "$home_pin" "$home"
printf 'lipstick=%s\nglacier-home=%s\nrodin-source-profile=%s\n' "$lip_pin" "$home_pin" 771d64d0bcf70f83f4fb0270595261f8133171f6 > "$artifact/source-pins.txt"
# Pin patch bytes to source-profile #148, and fail rather than patch wrong source.
python3 "$tools/verify-profile.py" "$src" > "$work/patches.txt"
while IFS= read -r patch; do
    git -C "$home" apply --check "$patch"
    git -C "$home" apply "$patch"
done < "$work/patches.txt"
# First source-build Lipstick's library and QML module; no suite of unrelated tests.
# eng_en is a standalone translation target installed with the library.
cmake -S "$lip" -B "$work/lip-build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_LIBDIR=lib64 -DCMAKE_SKIP_RPATH=ON
cmake --build "$work/lip-build" --parallel 4 --target lipstick-qt6 lipstickplugin eng_en | tee "$artifact/lipstick-build.log"
lipstage="$work/lip-stage"
# CI 52982213627 built both components; root install also demanded an
# unrelated unbuilt windowpixmapitem diagnostic tool. Stage only built modules.
DESTDIR="$lipstage" cmake --install "$work/lip-build/src"
DESTDIR="$lipstage" cmake --install "$work/lip-build/plugin"
liplib="$lipstage/usr/lib64/liblipstick-qt6.so.1.1"
readelf -h "$liplib" | grep -F AArch64
nm -D -C "$liplib" > "$artifact/lipstick-dynsyms.txt"
grep -F 'LipstickCompositorWindow::topLevel() const' "$artifact/lipstick-dynsyms.txt"
test -f "$lipstage/usr/lib64/qt6/qml/org/nemomobile/lipstick/liblipstickplugin.so"
# Use staged source-built library AND headers, not the donor RPM.
python3 "$tools/relocate-build-pc.py" "$lipstage/usr/lib64/pkgconfig/lipstick-qt6.pc" "$lipstage"
export PKG_CONFIG_PATH="$lipstage/usr/lib64/pkgconfig"
[[ $(pkg-config --variable=prefix lipstick-qt6) == "$lipstage/usr" ]]
pkg-config --cflags --libs lipstick-qt6 > "$artifact/lipstick-build-provider.txt"
grep -F -- "-L$lipstage/usr/lib64" "$artifact/lipstick-build-provider.txt"
grep -F -- "-I$lipstage/usr/include/lipstick-qt6" "$artifact/lipstick-build-provider.txt"
# Build exactly this Home using the newly-built Lipstick API; link trace is mandatory.
cmake -S "$home" -B "$work/home-build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_LIBDIR=lib64 -DCMAKE_SKIP_RPATH=ON -DUSE_SYSTEMD=OFF -DBUILD_TESTS=OFF -DUSE_GEOCLUE2=ON \
    -DCMAKE_EXE_LINKER_FLAGS=-Wl,-t -DCMAKE_SHARED_LINKER_FLAGS=-Wl,-t -DCMAKE_MODULE_LINKER_FLAGS=-Wl,-t
cmake --build "$work/home-build" --parallel 4 --verbose | tee "$artifact/glacier-build.log"
grep -F "$lipstage/usr/lib64/liblipstick-qt6.so" "$artifact/glacier-build.log"
homestage="$work/home-stage"
DESTDIR="$homestage" cmake --install "$work/home-build"
test -f "$homestage/usr/share/glacier-home/qml/RodinPanel.js"
test -f "$homestage/usr/share/glacier-home/qml/appswitcher/RodinOverviewCard.qml"
test -f "$homestage/usr/share/glacier-home/qml/statusbar/RodinHostReadout.qml"
# Runtime payload contains ONLY files built from these two source trees, in their
# expected reference root layout. No /etc, D-Bus policy, services or donor libs.
runtime="$work/runtime"
mkdir -p "$runtime/usr/"{bin,lib64,share}
cp -a "$lipstage/usr/lib64/"liblipstick-qt6.so* "$runtime/usr/lib64/"
mkdir -p "$runtime/usr/lib64/qt6/qml/org/nemomobile"
cp -a "$lipstage/usr/lib64/qt6/qml/org/nemomobile/lipstick" "$runtime/usr/lib64/qt6/qml/org/nemomobile/"
cp -a "$lipstage/usr/share/lipstick" "$runtime/usr/share/"
mkdir -p "$runtime/usr/share/translations"
cp -a "$lipstage/usr/share/translations/"lipstick-*.qm "$lipstage/usr/share/translations/lipstick_eng_en.qm" "$runtime/usr/share/translations/"
test -f "$runtime/usr/share/translations/lipstick-pt_BR.qm"
test -f "$runtime/usr/share/translations/lipstick_eng_en.qm"
cp -a "$homestage/usr/bin/lipstick" "$runtime/usr/bin/"
cp -a "$homestage/usr/lib64/"libglacierhomesearch.so* "$runtime/usr/lib64/"
cp -a "$homestage/usr/lib64/glacier-home" "$homestage/usr/lib64/glacier-settings" "$runtime/usr/lib64/"
cp -a "$homestage/usr/share/glacier-home" "$homestage/usr/share/glacier-settings" "$runtime/usr/share/"
python3 "$tools/audit-runtime.py" "$runtime" "$artifact"
(cd "$runtime"; find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$artifact/payload-sha256.txt"
(cd "$runtime"; tar --sort=name --mtime=@1798675200 --owner=0 --group=0 --numeric-owner -czf "$artifact/glacier-rodin-lipstick-home-obs-reference-aarch64.tar.gz" .)
cp "$lip/LICENSE.LGPL" "$artifact/LIPSTICK-LICENSE.LGPL"
cp "$home/"{COPYING.BSD,COPYING.MIT} "$artifact/"
(cd "$artifact"; sha256sum glacier-rodin-lipstick-home-obs-reference-aarch64.tar.gz > SHA256SUMS)
printf '%s\n' 'OBS_REFERENCE_SOURCE_BUILT_ELF_PASS_ONLY; ALARM_NATIVE_NOT_BUILT; HW_NOT_TESTED' | tee "$artifact/status.txt"
