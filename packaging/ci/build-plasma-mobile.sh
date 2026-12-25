#!/usr/bin/env bash
PRIMARY=plasma-mobile
. "$(dirname "$0")/lib.sh"
install_deps "plasma-mobile" cmake ninja extra-cmake-modules plasma-wayland-protocols vulkan-headers
fetch plasma-mobile
group "cmake plasma-mobile"
cmake -S "$WORK/plasma-mobile" -B "$WORK/plasma-mobile/build" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr -DKDE_INSTALL_LIBEXECDIR=lib \
    -DBUILD_TESTING=OFF -DCMAKE_C_COMPILER_LAUNCHER=ccache -DCMAKE_CXX_COMPILER_LAUNCHER=ccache
cmake --build "$WORK/plasma-mobile/build"
DESTDIR="$STAGE" cmake --install "$WORK/plasma-mobile/build"
endgroup
package plasma-mobile
