#!/usr/bin/env bash
PRIMARY=plasma-mobile
. "$(dirname "$0")/lib.sh"
install_deps "plasma-mobile" cmake ninja extra-cmake-modules plasma-wayland-protocols vulkan-headers
fetch plasma-mobile
# This patch is bound to the 6.8.4 source validated in the raster tutorial test.
nav_patch="$ROOT/patches/plasma-mobile/0006-navigation-raster-tutorial.patch"
if [[ "$(git -C "$WORK/plasma-mobile" rev-parse HEAD)" == 31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0 ]]; then
    git -C "$WORK/plasma-mobile" apply --check "$nav_patch"
    git -C "$WORK/plasma-mobile" apply "$nav_patch"
    note "Rodin Navigation tutorial raster-safe patch sha256=$(sha256sum "$nav_patch" | cut -d' ' -f1)"
else
    note "Rodin Navigation tutorial raster-safe patch not applied (source not pinned to 6.8.4)"
fi
group "cmake plasma-mobile"
folio_patch="$ROOT/patches/plasma-mobile/0007-folio-handset-drawer.patch"
if [[ "$(git -C "$WORK/plasma-mobile" rev-parse HEAD)" == 31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0 ]]; then
    git -C "$WORK/plasma-mobile" apply --check "$folio_patch"
    git -C "$WORK/plasma-mobile" apply "$folio_patch"
    note "Rodin Folio portrait drawer patch sha256=$(sha256sum "$folio_patch" | cut -d' ' -f1)"
else
    note "Rodin Folio portrait drawer patch not applied (source not pinned to 6.8.4)"
fi
cmake -S "$WORK/plasma-mobile" -B "$WORK/plasma-mobile/build" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr -DKDE_INSTALL_LIBEXECDIR=lib \
    -DBUILD_TESTING=OFF -DCMAKE_C_COMPILER_LAUNCHER=ccache -DCMAKE_CXX_COMPILER_LAUNCHER=ccache
cmake --build "$WORK/plasma-mobile/build"
DESTDIR="$STAGE" cmake --install "$WORK/plasma-mobile/build"
endgroup
package plasma-mobile
