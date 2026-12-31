#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# DeviceInfo only, never execute ARM binaries, never write sysroot/host libs.
set -euo pipefail
src=$(realpath "${1:?verified DeviceInfo source}")
sys=$(realpath "${2:?ALARM target sysroot}")
gcc=$(realpath "${3:?Debian cross GCC toolchain/usr directory}")
binutils=$(realpath "${4:?Debian cross binutils/usr directory}")
work=$(realpath "${5:?existing empty workdir}")
p=$(cd -- "$(dirname -- "$0")" && pwd)
cmake=${CMAKE:-cmake}
[[ "$(uname -m)" == x86_64 && -d $work && -z "$(ls -A "$work")" && $work != / ]] || exit 2
[[ $(cat "$src/.rodin-source-receipt.json" | python3 -c 'import sys,json;print(json.load(sys.stdin)["version"])') == 0.2.4-3 ]] || exit 2
for target in libyaml-cpp.so.0.9 libstdc++.so.6 libc.so.6 libgcc_s.so.1; do
    readelf -h "$sys/usr/lib/$target" | grep -q 'Machine:.*AArch64'
done
export LD_LIBRARY_PATH="$binutils/lib/x86_64-linux-gnu:$gcc/lib/x86_64-linux-gnu"
export PKG_CONFIG_LIBDIR="$sys/usr/lib/pkgconfig:$sys/usr/share/pkgconfig"
export PKG_CONFIG_SYSROOT_DIR="$sys" PKG_CONFIG_PATH= SOURCE_DATE_EPOCH=1798675200
include="$gcc/lib/gcc-cross/aarch64-linux-gnu/14/include"
cxxinc="$gcc/aarch64-linux-gnu/include/c++/14"
b="-B$binutils/aarch64-linux-gnu/bin/ -B$sys/usr/lib/ -ffile-prefix-map=$src=/usr/src/deviceinfo-0.2.4 -ffile-prefix-map=$work=/build/deviceinfo"
c="$b -nostdinc -isystem $include -isystem $sys/usr/include"
cxx="$b -nostdinc -nostdinc++ -isystem $include -isystem $cxxinc -isystem $cxxinc/aarch64-linux-gnu -isystem $cxxinc/backward -isystem $sys/usr/include"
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
set(CMAKE_CXX_FLAGS_INIT "$cxx")
set(CMAKE_EXE_LINKER_FLAGS_INIT "-L$sys/usr/lib -Wl,-t,-rpath-link,$sys/usr/lib")
set(CMAKE_SHARED_LINKER_FLAGS_INIT "-L$sys/usr/lib -Wl,-t,-rpath-link,$sys/usr/lib")
TOOLCHAIN
# -nostdinc keeps Debian target libc headers out. GCC14's own C++ headers
# are compiler inputs; dynamic libstdc++, libgcc, libc & yaml must resolve to ALARM.
"$cmake" -S "$src" -B "$work/build" -DCMAKE_TOOLCHAIN_FILE="$work/toolchain.cmake" \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_SKIP_RPATH=ON -DDISABLE_TESTS=ON -DWITH_EXTRAS=OFF \
  -DCMAKE_INSTALL_PREFIX=/opt/lomiri-rodin -DCMAKE_INSTALL_SYSCONFDIR=/opt/lomiri-rodin/etc -DCMAKE_INSTALL_LIBDIR=lib
"$cmake" --build "$work/build" --parallel 2 | tee "$work/link-trace.txt"
# Require a trace for each target runtime input, and reject Debian target library paths.
for so in libyaml-cpp.so libstdc++.so libgcc_s.so.1 libc.so.6 Scrt1.o; do
    grep -Fx "$sys/usr/lib/$so" "$work/link-trace.txt" >/dev/null
    if grep -F "/aarch64-linux-gnu/lib/$so" "$work/link-trace.txt" >/dev/null; then exit 3; fi
done
DESTDIR="$work/staged" "$cmake" --install "$work/build"
python3 "$p/../check.py" stage "$work/staged"
python3 "$p/elf-audit.py" "$work/staged" "$sys" > "$work/elf-audit.json"
cat "$work/elf-audit.json"
