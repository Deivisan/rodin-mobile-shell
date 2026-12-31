#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Native provider compilation only on a disposable AArch64 CI container.
set -euo pipefail
[[ $(uname -m) == aarch64 && -n ${GITHUB_ACTIONS:-} && ${RODIN_NATIVE_APP_CI:-} == 1 && ! -d /proc/device-tree ]] || { echo DISPOSABLE_ALARM_ARM64_ONLY; exit 2; }
. /etc/os-release
[[ $ID == archarm || $ID == arch ]] || exit 2
root=$(pwd -P)
here="$root/packaging/lomiri-rodin/native/app-ci"
native="$here/.."
artifact="$root/dist/lomiri-app-providers"
mkdir -p "$artifact"
prefix=/opt/lomiri-rodin
[[ ! -e $prefix ]] || { echo 'fresh private prefix required'; exit 2; }
click="$root/ci-inputs/click/lomiri-click-providers-aarch64.tar.gz"
api="$root/ci-inputs/lomiri-rodin-api28-arm64.tar.gz"
test -s "$click"; test -s "$api"
# Run provider checks in an isolated staging root before installing any prior artifact.
work=$(mktemp -d)
printf '%s  %s\n' d97f014ec0423960a9e80e543ecbb052d13e92e48c95e05b0437bc89b069f24f "$click" 47425eaab79d0e5c15c8239b793132700e917d7b639d9b2bd52071898a7da39d "$api" | sha256sum -c -
grep -q '^DisableSandbox' /etc/pacman.conf || sed -i '/^\[options\]/a DisableSandbox' /etc/pacman.conf
sed -i 's/^CheckSpace/#CheckSpace/' /etc/pacman.conf
printf '%s\n' 'Server = https://de3.mirror.archlinuxarm.org/$arch/$repo' > /etc/pacman.d/mirrorlist
toolkit=(apparmor autoconf automake base-devel binutils bzip2 ca-certificates cmake cmake-extras curl
  dbus dpkg gcc gettext git glib2 glib2-devel glibc gobject-introspection gobject-introspection-runtime
  gtest gzip intltool json-glib libgcc libgee libgirepository libstdc++ libtool lttng-ust make ninja
  patch patchelf perl pkgconf python python-gobject sqlite systemd systemd-libs tar vala xz zeitgeist)
pacman -Syu --noconfirm --needed "${toolkit[@]}"
pacman -Q > "$artifact/build-abi.txt"
python3 "$here/check-toolkit.py" "$artifact/build-abi.txt"
python3 "$here/stage-inputs.py" click "$click" "$work/click-stage"
python3 "$here/stage-inputs.py" api28 "$api" "$work/api-stage"
for t in g-ir-scanner g-ir-compiler gdbus-codegen lttng-gen-tp cc c++; do command -v "$t"; done
for mod in glib-2.0 gobject-2.0 gio-2.0 gio-unix-2.0 json-glib-1.0 gobject-introspection-1.0 zeitgeist-2.0 lttng-ust libcurl dbus-1 sqlite3 libapparmor systemd; do
    pkg-config --exists "$mod"
    printf '%s=%s\n' "$mod" "$(pkg-config --modversion "$mod")"
done > "$artifact/toolkit-pkgconfig.txt"
export LC_ALL=C SOURCE_DATE_EPOCH=1798675200
export PKG_CONFIG_PATH="$prefix/lib/pkgconfig:$prefix/share/pkgconfig"
export PATH="$prefix/bin:$PATH"
export LD_LIBRARY_PATH="$prefix/lib"
export GI_TYPELIB_PATH="$prefix/lib/girepository-1.0"
export GI_SCANNER_DISABLE_CACHE=1
merge_stage() {
    local staged=$1
    python3 "$native/check.py" stage "$staged"
    mkdir -p "$prefix"
    while IFS= read -r -d '' f; do
        local rel=${f#"$staged$prefix/"}
        [[ ! -e "$prefix/$rel" && ! -L "$prefix/$rel" ]] || { echo "provider collision: $rel" >&2; exit 3; }
    done < <(find "$staged$prefix" \( -type f -o -type l \) -print0)
    cp -a "$staged$prefix/." "$prefix/"
}
merge_stage "$work/click-stage"
merge_stage "$work/api-stage"
pkg-config --exists 'properties-cpp = 0.0.3' 'click-0.4 = 0.5.2' 'dbustest-1 = 19.04.0' 'liblomiri-api = 0.2.0'
"$prefix/qa/click-probe-arm64"
mkdir "$work/sources"
python3 "$native/prepare-sources.py" "$work/sources" lomiri-app-launch lomiri-url-dispatcher
source_root="$work/sources/source"
# The real LAL shared target and native GIR. Disable Mir1 and service/utility
# builds; this is NOT a functional AppLaunch service or QtMir.
common=(-G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$prefix" -DCMAKE_INSTALL_LIBDIR=lib
  -DCMAKE_SKIP_RPATH=ON "-DCMAKE_SHARED_LINKER_FLAGS=-L$prefix/lib -Wl,-rpath-link,$prefix/lib"
  "-DCMAKE_EXE_LINKER_FLAGS=-L$prefix/lib -Wl,-rpath-link,$prefix/lib")
cmake -S "$source_root/lomiri-app-launch" -B "$work/lal-build" "${common[@]}" \
  -DENABLE_TESTS=OFF -DENABLE_COVERAGE=OFF -DENABLE_MIRCLIENT=OFF -DUSE_SYSTEMD=ON \
  -DLOMIRI_APP_LAUNCH_ARCH=aarch64-linux-gnu "-DINTROSPECTION_SCANNER_ARGS=--library-path=$work/lal-build/liblomiri-app-launch"
cmake --build "$work/lal-build" --target lomiri-launcher --parallel 2 | tee "$artifact/lal-build.log"
LD_LIBRARY_PATH="$work/lal-build/liblomiri-app-launch:$LD_LIBRARY_PATH" \
  cmake --build "$work/lal-build" --target gir-typelibs-LomiriAppLaunch-0.typelib --parallel 2 | tee "$artifact/lal-gir-build.log"
DESTDIR="$work/lal-stage" cmake --install "$work/lal-build/liblomiri-app-launch"
merge_stage "$work/lal-stage"
pkg-config --exists 'lomiri-app-launch-0 = 0.2.0'
test -f "$prefix/share/gir-1.0/LomiriAppLaunch-0.gir"
test -f "$prefix/lib/girepository-1.0/LomiriAppLaunch-0.typelib"
grep -F 'shared-library="liblomiri-app-launch.so.0"' "$prefix/share/gir-1.0/LomiriAppLaunch-0.gir"
python3 - <<'PY' | tee "$artifact/lal-gir-probe.txt"
import gi
gi.require_version("LomiriAppLaunch", "0")
from gi.repository import LomiriAppLaunch
assert callable(LomiriAppLaunch.get_primary_pid)
print("LAL_NATIVE_GIR_IMPORT_PASS_ONLY")
PY
# Build the client library + generated DBus bindings only: not the service,
# URL database, desktop tools, app hooks, or GUI.
cmake -S "$source_root/lomiri-url-dispatcher" -B "$work/url-build" "${common[@]}" \
  -Denable_mirclient=OFF -Denable_lcov=OFF -Dwerror=OFF -DLOCAL_INSTALL=ON
cmake --build "$work/url-build" --target dispatcher --parallel 2 | tee "$artifact/url-build.log"
DESTDIR="$work/url-stage" cmake --install "$work/url-build/liblomiri-url-dispatcher"
merge_stage "$work/url-stage"
pkg-config --exists 'lomiri-url-dispatcher = 0'
cc -std=gnu11 -Werror $(pkg-config --cflags lomiri-app-launch-0 lomiri-url-dispatcher) \
  "$here/provider-probe.c" $(pkg-config --libs lomiri-app-launch-0 lomiri-url-dispatcher) \
  "-Wl,-rpath-link,$prefix/lib" -o "$prefix/qa/app-provider-probe-arm64"
"$prefix/qa/app-provider-probe-arm64" | tee "$artifact/native-probe.txt"
stage="$work/final-stage"; mkdir -p "$stage/opt"; cp -a "$prefix" "$stage/opt/"
python3 "$native/check.py" stage "$stage"
python3 "$native/cross-deviceinfo/elf-audit.py" "$stage" / \
  --file lib/libdbustest.so.1.0.0 --file bin/dbus-test-runner --file lib/libclick-0.4.so.0.4.0 \
  --file qa/click-probe-arm64 --file lib/liblomiri-api.so.0.2 \
  --file lib/liblomiri-app-launch.so.0.0.0 --file lib/liblomiri-url-dispatcher.so.0.0.0 \
  --file qa/app-provider-probe-arm64 > "$artifact/elf-evidence.json"
for mod in properties-cpp dbustest-1 click-0.4 liblomiri-api lomiri-app-launch-0 lomiri-url-dispatcher; do
    printf '%s=%s\n' "$mod" "$(pkg-config --modversion "$mod")"
done > "$artifact/provider-versions.txt"
(cd "$stage"; tar --sort=name --mtime=@1798675200 --numeric-owner --owner=0 --group=0 -czf "$artifact/lomiri-app-providers-aarch64.tar.gz" .)
cp "$here/toolkit-lock.json" "$native/evidence/sources-lock.json" "$artifact/"
cp -a "$work/sources/archives" "$artifact/source-archives"
cp -a "$root/ci-inputs/click/source-archives/." "$artifact/source-archives/"
# Prior exact API archive includes matching full source / recipe. Neither
# prior archive contains any donor system/firmware binary.
cp "$api" "$artifact/lomiri-rodin-api28-arm64.tar.gz"
cp "$here/"{build-ci.sh,check-toolkit.py,stage-inputs.py,provider-probe.c} "$artifact/"
cp -a "$root/ci-inputs/click/"{build-ci.sh,check-toolkit.py,click-probe.c,toolkit-lock.json} "$artifact/source-archives/" 
(cd "$artifact"; sha256sum lomiri-app-providers-aarch64.tar.gz lomiri-rodin-api28-arm64.tar.gz > SHA256SUMS)
printf '%s\n' 'LAL_URL_CLIENT_LIB_GIR_NATIVE_CI_PASS_ONLY; SERVICES_NOT_BUILT; MIR_QTMIR_NOT_BUILT; HW_NOT_TESTED' | tee "$artifact/status.txt"
