#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Header-only properties-cpp and one small cross C++ library. No full Mir, no target execution.
set -euo pipefail
sources=$(realpath "${1:?directory of verified source trees}")
base=$(realpath "${2:?ALARM target sysroot from DeviceInfo}")
gcc=$(realpath "${3:?Debian GCC toolchain/usr}")
binutils=$(realpath "${4:?Debian binutils/usr}")
cache=$(realpath "${5:?private archive cache}")
work=$(realpath "${6:?empty private workdir}")
p=$(cd -- "$(dirname -- "$0")" && pwd)
cmake=${CMAKE:-cmake}
[[ $(uname -m) == x86_64 && -d $work && -z "$(ls -A "$work")" && $work != / && $cache != / ]] || exit 2
for pin in properties-cpp=0.0.4-1 process-cpp=3.1.1-1; do
  n=${pin%=*};ver=${pin#*=}
  [[ $(python3 -c 'import sys,json;print(json.load(open(sys.argv[1]))["version"])' "$sources/$n/.rodin-source-receipt.json") == "$ver" ]]
done
sys="$work/sysroot"; staged="$work/staged"; prefix="$staged/opt/lomiri-rodin"
mkdir -p "$sys" "$work/cmake-extras"
cp -a --reflink=auto "$base/." "$sys/"
python3 "$p/prepare-inputs.py" "$cache" "$sys" "$work/cmake-extras"
export SOURCE_DATE_EPOCH=1798675200
"$cmake" -S "$sources/properties-cpp" -B "$work/properties" -DCMAKE_BUILD_TYPE=Release \
  -DPROPERTIES_CPP_ENABLE_DOC_GENERATION=OFF -DBUILD_TESTING=OFF \
  -DCMAKE_INSTALL_PREFIX=/opt/lomiri-rodin -DCMAKE_INSTALL_LIBDIR=lib \
  "-DCoverageReport_DIR=$work/cmake-extras/usr/share/cmake/CoverageReport"
"$cmake" --build "$work/properties" --parallel 2
DESTDIR="$staged" "$cmake" --install "$work/properties"
PKG_CONFIG_SYSROOT_DIR="$staged" PKG_CONFIG_LIBDIR="$prefix/lib/pkgconfig" \
  pkg-config --modversion properties-cpp
# Execute only a native x86 consumer of the architecture-neutral installed headers.
c++ -std=c++17 -Werror -pthread -I"$prefix/include" "$p/property-probe.cpp" -o "$work/property-probe"
"$work/property-probe"
cp -a "$staged/opt" "$sys/"
# Reuse the existing cross toolchain and base; no rebuilding DeviceInfo.
i="$gcc/lib/gcc-cross/aarch64-linux-gnu/14/include"
j="$gcc/aarch64-linux-gnu/include/c++/14"
b="-B$binutils/aarch64-linux-gnu/bin/ -B$sys/usr/lib/ -ffile-prefix-map=$sources/process-cpp=/usr/src/process-cpp-3.1.1 -ffile-prefix-map=$work=/build/process-provider"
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
set(CMAKE_EXE_LINKER_FLAGS_INIT "-L$sys/usr/lib -Wl,-t,-rpath-link,$sys/usr/lib")
set(CMAKE_SHARED_LINKER_FLAGS_INIT "-L$sys/usr/lib -Wl,-t,-rpath-link,$sys/usr/lib")
TOOLCHAIN
export LD_LIBRARY_PATH="$binutils/lib/x86_64-linux-gnu:$gcc/lib/x86_64-linux-gnu"
export PKG_CONFIG_SYSROOT_DIR="$sys" PKG_CONFIG_LIBDIR="$sys/opt/lomiri-rodin/lib/pkgconfig:$sys/usr/lib/pkgconfig:$sys/usr/share/pkgconfig" PKG_CONFIG_PATH=
pkg-config --exists properties-cpp
"$cmake" -S "$sources/process-cpp" -B "$work/process" -DCMAKE_TOOLCHAIN_FILE="$work/toolchain.cmake" \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_SKIP_RPATH=ON -DCMAKE_INSTALL_PREFIX=/opt/lomiri-rodin \
  -DCMAKE_INSTALL_LIBDIR=lib -DBUILD_TESTING=OFF -DPROCESS_CPP_ENABLE_DOC_GENERATION=OFF \
  "-DBoost_DIR=$sys/usr/lib/cmake/Boost-1.93.0"
"$cmake" --build "$work/process" --parallel 2 | tee "$work/link-trace.txt"
for lib in libboost_iostreams.so.1.93.0 libstdc++.so libgcc_s.so.1 libc.so.6; do grep -Fx "$sys/usr/lib/$lib" "$work/link-trace.txt"; done
DESTDIR="$staged" "$cmake" --install "$work/process"
# A real C++ consumer compiles/links the installed providers via their .pc files;
# this AArch64 executable is NOT run.
export PKG_CONFIG_SYSROOT_DIR="$staged" PKG_CONFIG_LIBDIR="$prefix/lib/pkgconfig"
pkg-config --modversion properties-cpp process-cpp
mkdir -p "$prefix/qa"
"$gcc/bin/aarch64-linux-gnu-g++-14" $cx --sysroot="$sys" -std=c++17 -Werror \
  $(pkg-config --cflags properties-cpp process-cpp) "$p/process-probe.cpp" \
  -L"$sys/usr/lib" $(pkg-config --libs process-cpp) -Wl,-rpath-link,"$sys/usr/lib",-rpath-link,"$prefix/lib" \
  -o "$prefix/qa/process-probe-arm64"
python3 "$p/../check.py" stage "$staged"
python3 "$p/../cross-deviceinfo/elf-audit.py" "$staged" "$sys" \
  --file lib/libprocess-cpp.so.3.0.0 --file qa/process-probe-arm64 > "$work/elf-audit.json"
