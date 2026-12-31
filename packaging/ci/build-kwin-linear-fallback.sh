#!/usr/bin/env bash
# Manual CI-only experiment; never install or start on the device.
PRIMARY=kwin
. "$(dirname "$0")/lib.sh"
VERSION=6.8.4
SOURCE_SHA=f5aab060c861f0961b747585da631d7bd781052d5096335af2afbec535daad2b
ARCH_PATCH=610e4f3b0fa4c97838f28c981321e8ec2068aef2
ARCH_PATCH_SHA=82e522e47e8eb316a6a4c75c602c32226687678d21267889bf6066900022c8f2
[[ $(uname -m) == aarch64 ]]
install_deps "kwin" extra-cmake-modules kdoctools krunner plasma-wayland-protocols python vulkan-headers wayland-protocols xorg-xwayland cmake ninja curl pkgconf
group "source: exact KDE release + Arch kwin 6.8.4-3 patch"
curl -fL --retry 3 "https://download.kde.org/stable/plasma/$VERSION/kwin-$VERSION.tar.xz" -o "$WORK/kwin-$VERSION.tar.xz"
curl -fL --retry 3 "https://invent.kde.org/plasma/kwin/-/commit/$ARCH_PATCH.patch" -o "$WORK/arch-kwin.patch"
printf '%s  %s\n%s  %s\n' "$SOURCE_SHA" "$WORK/kwin-$VERSION.tar.xz" "$ARCH_PATCH_SHA" "$WORK/arch-kwin.patch" | sha256sum -c -
tar -xf "$WORK/kwin-$VERSION.tar.xz" -C "$WORK"
SRC="$WORK/kwin-$VERSION"
patch --batch --forward -d "$SRC" -p1 < "$WORK/arch-kwin.patch"
patch --batch --forward --dry-run -d "$SRC" -p1 < "$ROOT/patches/kwin/0001-explicit-nested-linear-udmabuf.patch"
patch --batch --forward -d "$SRC" -p1 < "$ROOT/patches/kwin/0001-explicit-nested-linear-udmabuf.patch"
note "kwin tag=v6.8.4 commit=0fc378024a1bc85c6105a347cba626e2e9051bb6 source_sha256=$SOURCE_SHA"
note "arch_patch=$ARCH_PATCH sha256=$ARCH_PATCH_SHA"
note "rodin_patch_sha256=$(sha256sum "$ROOT/patches/kwin/0001-explicit-nested-linear-udmabuf.patch" | cut -d' ' -f1)"
endgroup

group "ARM64 format contract negative tests (same helper, no display/GPU)"
g++ -std=c++23 -Wall -Wextra -Werror -fPIC -I"$SRC/src/wayland-client" \
    "$ROOT/tests/kwin-linear-fallback-contract.cpp" \
    $(pkg-config --cflags --libs Qt6Core libdrm) -o "$WORK/kwin-linear-contract"
"$WORK/kwin-linear-contract" | tee "$DIST/contract-test.txt"
endgroup
group "build KWin ARM64 (CI only)"
# Match the ARM distro reference, not CMake Release's implicit -O3 or an
# unconfigured non-makepkg link (which had introduced extra direct dependencies).
# The installed baseline .BUILDINFO uses the same GCC/glibc/Qt and !lto/!debug.
export CFLAGS="-march=armv8-a -mno-omit-leaf-frame-pointer -O2 -pipe -fstack-protector-strong -fno-plt -fexceptions -Wp,-D_FORTIFY_SOURCE=3 -Wformat -Werror=format-security -fstack-clash-protection -fno-omit-frame-pointer"
export CXXFLAGS="$CFLAGS -Wp,-D_GLIBCXX_ASSERTIONS"
export LDFLAGS="-Wl,-O1 -Wl,--sort-common -Wl,--as-needed -Wl,-z,relro -Wl,-z,now -Wl,-z,pack-relative-relocs"
note 'distro_recipe=kwin-6.8.4-3-arm64-makepkg-flags-v2 (!lto,!debug)'
cmake -S "$SRC" -B "$WORK/kwin-build" -G Ninja \
    -DCMAKE_INSTALL_PREFIX=/usr -DKDE_INSTALL_LIBEXECDIR=lib \
    -DBUILD_TESTING=OFF -DCMAKE_C_COMPILER_LAUNCHER=ccache -DCMAKE_CXX_COMPILER_LAUNCHER=ccache
cmake --build "$WORK/kwin-build" --parallel 4
DESTDIR="$STAGE" cmake --install "$WORK/kwin-build"
endgroup
package kwin-linear-fallback
# ABI inventory accompanies isolated candidate; build does not constitute runtime success.
(cd "$DIST"; sha256sum kwin-linear-fallback-aarch64-alarm.tar.zst > SHA256SUMS)
