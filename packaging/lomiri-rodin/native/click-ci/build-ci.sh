#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Native AArch64 CI provider build, never a host/phone installation.
set -euo pipefail
[[ $(uname -m) == aarch64 && -n ${GITHUB_ACTIONS:-} && ${RODIN_NATIVE_CLICK_CI:-} == 1 && ! -d /proc/device-tree ]] || { echo DISPOSABLE_ALARM_ARM64_ONLY; exit 2; }
. /etc/os-release
[[ $ID == archarm || $ID == arch ]] || exit 2
root=$(pwd -P)
here="$root/packaging/lomiri-rodin/native/click-ci"; native="$here/.."
artifact="$root/dist/lomiri-click-providers"; mkdir -p "$artifact"
prefix=/opt/lomiri-rodin
[[ ! -e $prefix ]] || { echo 'fresh private prefix required'; exit 2; }
# Native ALARM toolkit only in the disposable CI container. Preserve package signature checks.
grep -q '^DisableSandbox' /etc/pacman.conf || sed -i '/^\[options\]/a DisableSandbox' /etc/pacman.conf
sed -i 's/^CheckSpace/#CheckSpace/' /etc/pacman.conf
printf '%s\n' 'Server = https://de3.mirror.archlinuxarm.org/$arch/$repo' > /etc/pacman.d/mirrorlist
toolkit=(base-devel git curl ca-certificates dpkg cmake cmake-extras ninja python python-gobject
  pkgconf vala glib2 glib2-devel libgee json-glib gobject-introspection gobject-introspection-runtime
  libgirepository dbus intltool gettext gcc glibc libgcc libstdc++ autoconf automake libtool make binutils perl patch xz bzip2 tar gzip patchelf)
pacman -Syu --noconfirm --needed "${toolkit[@]}"
pacman -Q > "$artifact/build-abi.txt"
python3 "$here/check-toolkit.py" "$artifact/build-abi.txt"
for t in valac g-ir-compiler gdbus gdbus-codegen autoreconf intltoolize; do command -v "$t"; done
for mod in glib-2.0 gobject-2.0 gio-2.0 gio-unix-2.0 gee-0.8 json-glib-1.0 gobject-introspection-1.0; do
    pkg-config --exists "$mod"
    printf '%s=%s\n' "$mod" "$(pkg-config --modversion "$mod")"
done > "$artifact/toolkit-pkgconfig.txt"
export LC_ALL=C SOURCE_DATE_EPOCH=1798675200
work=$(mktemp -d)
mkdir "$work/sources"
python3 "$native/prepare-sources.py" "$work/sources" properties-cpp dbus-test-runner click
source_root="$work/sources/source"
# All provider files enter a private CI prefix only after a stage scanner and collision check.
export PKG_CONFIG_PATH="$prefix/lib/pkgconfig:$prefix/share/pkgconfig"
export PATH="$prefix/bin:$PATH"
export LD_LIBRARY_PATH="$prefix/lib"
export GI_TYPELIB_PATH="$prefix/lib/girepository-1.0"
export CFLAGS="-O2 -std=gnu11"
merge_stage() {
    local staged=$1
    # libtool installs executable RUNPATHs for non-system prefixes. Remove only
    # known source-owned build/private paths; all consumers use a scoped env.
    while IFS= read -r -d '' elf; do
        if readelf -h "$elf" >/dev/null 2>&1; then
            local rpath
            rpath=$(patchelf --print-rpath "$elf")
            if [[ -n $rpath ]]; then
                local component
                IFS=: read -r -a paths <<< "$rpath"
                for component in "${paths[@]}"; do
                    [[ $component == "$prefix/lib" || $component == "$work/"* ]] || {
                        printf 'unexpected source ELF RPATH: %s %s\n' "$elf" "$rpath" >&2; exit 3; }
                done
                patchelf --remove-rpath "$elf"
                printf 'removed source-owned RPATH %s\n' "${elf#"$staged"}" >> "$artifact/rpath-normalization.txt"
            fi
        fi
    done < <(find "$staged$prefix" -type f -print0)
    python3 "$native/check.py" stage "$staged"
    if [[ ! -d $prefix ]]; then mkdir -p "$prefix"; fi
    while IFS= read -r -d '' f; do
        local rel=${f#"$staged$prefix/"}
        [[ ! -e "$prefix/$rel" && ! -L "$prefix/$rel" ]] || { echo "provider collision: $rel" >&2; exit 3; }
    done < <(find "$staged$prefix" \( -type f -o -type l \) -print0)
    cp -a "$staged$prefix/." "$prefix/"
}
# Properties is a real header-only provider required by the Click configure step.
cmake -S "$source_root/properties-cpp" -B "$work/properties-build" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$prefix" -DCMAKE_INSTALL_LIBDIR=lib \
    -DBUILD_TESTING=OFF -DPROPERTIES_CPP_ENABLE_DOC_GENERATION=OFF
cmake --build "$work/properties-build" --parallel 2
DESTDIR="$work/properties-stage" cmake --install "$work/properties-build"
merge_stage "$work/properties-stage"
pkg-config --exists 'properties-cpp = 0.0.3'
# Build the real DBusTest C library and runner. This is a build-time prerequisite
# for Click and a genuine future provider for AppLaunch/URLDispatcher.
cd "$source_root/dbus-test-runner"
intltoolize --force --copy
autoreconf -fi
./configure --prefix="$prefix" --libdir="$prefix/lib" --sysconfdir="$prefix/etc" --localstatedir="$prefix/var" --disable-static
make -j2 -C libdbustest | tee "$artifact/dbustest-build.log"
make -j2 -C src | tee -a "$artifact/dbustest-build.log"
make -C libdbustest DESTDIR="$work/dbustest-stage" install
make -C src DESTDIR="$work/dbustest-stage" install
make -C data DESTDIR="$work/dbustest-stage" install
merge_stage "$work/dbustest-stage"
pkg-config --exists 'dbustest-1 >= 14.04.0'
test -x "$prefix/bin/dbus-test-runner"
dbus-test-runner --help > "$artifact/dbustest-help.txt"
# Click Vala library + GIR + typelib from the original source. Do NOT build the
# top-level Python apt service, Click hooks, preload, schroot, or systemd units.
cd "$source_root/click"
./autogen.sh
./configure --prefix="$prefix" --libdir="$prefix/lib" --sysconfdir="$prefix/etc" \
    --localstatedir="$prefix/var" --with-default-root="$prefix/var/click-packages" --disable-systemd
make -j2 -C lib/click | tee "$artifact/click-build.log"
make -C lib/click DESTDIR="$work/click-stage" install
merge_stage "$work/click-stage"
pkg-config --exists 'click-0.4 >= 0.4.18'
test -f "$prefix/share/gir-1.0/Click-0.4.gir"
test -f "$prefix/lib/girepository-1.0/Click-0.4.typelib"
grep -F 'shared-library="libclick-0.4.so.0"' "$prefix/share/gir-1.0/Click-0.4.gir"
# Native ARM64 C and introspection consumers, no user Click DB or app/hook execution.
mkdir -p "$prefix/qa"
cc -std=gnu11 -Werror $(pkg-config --cflags click-0.4 gobject-2.0) "$here/click-probe.c" \
  $(pkg-config --libs click-0.4 gobject-2.0) -o "$prefix/qa/click-probe-arm64"
"$prefix/qa/click-probe-arm64"
python3 - <<'PY' | tee "$artifact/gir-probe.txt"
import gi
gi.require_version("Click","0.4")
from gi.repository import Click, GObject
assert GObject.type_is_a(Click.DB.__gtype__, GObject.TYPE_OBJECT)
print("CLICK_GIR_NATIVE_TYPE_REGISTRATION_PASS")
PY
# Final ELF and metadata evidence for a private dependency stage.
stage="$work/final-stage"; mkdir -p "$stage/opt"; cp -a "$prefix" "$stage/opt/"
python3 "$native/check.py" stage "$stage"
python3 "$native/cross-deviceinfo/elf-audit.py" "$stage" / \
    --file lib/libdbustest.so.1.0.0 --file bin/dbus-test-runner \
    --file lib/libclick-0.4.so.0.4.0 --file qa/click-probe-arm64 > "$artifact/elf-evidence.json"
for mod in properties-cpp dbustest-1 click-0.4; do
    version=$(pkg-config --modversion "$mod")
    printf '%s=%s\n' "$mod" "$version"
done > "$artifact/provider-versions.txt"
(cd "$stage"; tar --sort=name --mtime=@1798675200 --numeric-owner --owner=0 --group=0 -czf "$artifact/lomiri-click-providers-aarch64.tar.gz" .)
cp "$here/toolkit-lock.json" "$native/evidence/sources-lock.json" "$artifact/"
cp -a "$work/sources/archives" "$artifact/source-archives"
# Corresponding public source archives + recipe, not any host or system package.
cp "$here/"{build-ci.sh,check-toolkit.py,click-probe.c} "$artifact/"
(cd "$artifact"; sha256sum lomiri-click-providers-aarch64.tar.gz > SHA256SUMS)
printf '%s\n' 'CLICK_LIB_GIR_NATIVE_CI_PASS_ONLY; CLICK_SERVICES_NOT_BUILT; QTMIR_NOT_BUILT; HW_NOT_TESTED' | tee "$artifact/status.txt"
