#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Build actual Qt5 API28 source against the pinned ALARM Qt5 sysroot, no host installation.
set -euo pipefail
source=$(realpath "${1:?verified lomiri-api source}")
base=$(realpath "${2:?verified ALARM Qt5 target sysroot}")
gcc=$(realpath "${3:?cross GCC usr}")
binutils=$(realpath "${4:?cross binutils usr}")
work=$(realpath "${5:?empty workdir}")
p=$(cd -- "$(dirname -- "$0")" && pwd)
cmake=${CMAKE:-cmake}
[[ $(uname -m) == x86_64 && -d $work && -z "$(ls -A "$work")" && $work != / ]]
[[ $(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["version"])' "$source/.rodin-source-receipt.json") == 0.3.2-2 ]]
[[ ! -e $base/opt/lomiri-rodin/lib/pkgconfig/lomiri-shell-application.pc ]]
sys="$work/sysroot"; staged="$work/staged"; prefix="$staged/opt/lomiri-rodin"
mkdir -p "$sys"
cp -a --reflink=auto "$base/." "$sys/"
i="$gcc/lib/gcc-cross/aarch64-linux-gnu/14/include";j="$gcc/aarch64-linux-gnu/include/c++/14"
b="-B$binutils/aarch64-linux-gnu/bin/ -B$sys/usr/lib/ -ffile-prefix-map=$source=/usr/src/lomiri-api-0.3.2 -ffile-prefix-map=$work=/build/lomiri-api"
c="$b -nostdinc -isystem $i -isystem $sys/usr/include"
cx="$b -nostdinc -nostdinc++ -isystem $i -isystem $j -isystem $j/aarch64-linux-gnu -isystem $j/backward -isystem $sys/usr/include"
cat > "$work/toolchain.cmake" <<TOOLCHAIN
set(CMAKE_SYSTEM_NAME Linux)
set(CMAKE_SYSTEM_PROCESSOR aarch64)
set(CMAKE_SYSROOT "$sys")
set(CMAKE_FIND_ROOT_PATH "$sys")
set(CMAKE_C_COMPILER "$gcc/bin/aarch64-linux-gnu-gcc-14")
set(CMAKE_CXX_COMPILER "$gcc/bin/aarch64-linux-gnu-g++-14")
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)
set(CMAKE_C_FLAGS_INIT "$c")
set(CMAKE_CXX_FLAGS_INIT "$cx")
set(CMAKE_SHARED_LINKER_FLAGS_INIT "-L$sys/usr/lib -Wl,-t,-rpath-link,$sys/usr/lib")
set(CMAKE_MODULE_LINKER_FLAGS_INIT "-L$sys/usr/lib -Wl,-t,-rpath-link,$sys/usr/lib")
TOOLCHAIN
export LD_LIBRARY_PATH="$binutils/lib/x86_64-linux-gnu:$gcc/lib/x86_64-linux-gnu"
export PKG_CONFIG_SYSROOT_DIR="$sys" PKG_CONFIG_LIBDIR="$sys/usr/lib/pkgconfig:$sys/usr/share/pkgconfig:$sys/opt/lomiri-rodin/lib/pkgconfig" PKG_CONFIG_PATH=
export SOURCE_DATE_EPOCH=1798675200
[[ $(pkg-config --modversion Qt5Core) == 5.15.19 ]]
"$cmake" -S "$source" -B "$work/build" -DCMAKE_TOOLCHAIN_FILE="$work/toolchain.cmake" \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_SKIP_RPATH=ON -DNO_TESTS=ON -DENABLE_QT6=OFF -DWerror=OFF \
    -DCMAKE_DISABLE_FIND_PACKAGE_Doxygen=ON -DCMAKE_INSTALL_PREFIX=/opt/lomiri-rodin -DCMAKE_INSTALL_LIBDIR=lib
"$cmake" --build "$work/build" --parallel 2 | tee "$work/link-trace.txt"
for lib in libglib-2.0.so libstdc++.so libc.so.6; do grep -Fx "$sys/usr/lib/$lib" "$work/link-trace.txt"; done
DESTDIR="$staged" "$cmake" --install "$work/build"
cp -a "$staged/opt" "$sys/"
pkg-config --exists 'lomiri-shell-application = 28'
pkg-config --modversion lomiri-shell-application liblomiri-api Qt5Core
mkdir -p "$prefix/qa"
"$gcc/bin/aarch64-linux-gnu-g++-14" $cx --sysroot="$sys" -std=c++17 -fPIC -Werror \
    $(pkg-config --cflags lomiri-shell-application Qt5Quick) "$p/api28-probe.cpp" \
    -L"$sys/usr/lib" $(pkg-config --libs lomiri-shell-application) \
    -Wl,-rpath-link,"$sys/usr/lib",-rpath-link,"$sys/opt/lomiri-rodin/lib" \
    -o "$prefix/qa/api28-probe-arm64"
python3 "$p/../check.py" stage "$staged"
python3 "$p/../cross-deviceinfo/elf-audit.py" "$staged" "$sys" \
    --file lib/liblomiri-api.so.0.2 --file qa/api28-probe-arm64 > "$work/elf-audit.json"
