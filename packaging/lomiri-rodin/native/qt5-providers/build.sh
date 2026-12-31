#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# GSettings-Qt cross provider only; host moc codegen, never execute ARM.
set -euo pipefail
source=$(realpath "${1:?gsettings-qt verified source}")
base=$(realpath "${2:?ALARM base sysroot}")
gcc=$(realpath "${3:?Debian cross GCC usr}")
binutils=$(realpath "${4:?Debian cross binutils usr}")
cache=$(realpath "${5:?private archive cache}")
work=$(realpath "${6:?empty workdir}")
p=$(cd -- "$(dirname -- "$0")" && pwd)
cmake=${CMAKE:-cmake}
[[ $(uname -m) == x86_64 && -d $work && -z "$(ls -A "$work")" && $work != / && $cache != / ]]
[[ $(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["version"])' "$source/.rodin-source-receipt.json") == 1.1.1-2 ]]
sys="$work/sysroot"; host="$work/hosttools"; staged="$work/staged"; prefix="$staged/opt/lomiri-rodin"
mkdir -p "$sys" "$host"
cp -a --reflink=auto "$base/." "$sys/"
python3 "$p/prepare-inputs.py" "$cache" "$sys" "$host"
cp -a "$source" "$work/gsettings-src"
src="$work/gsettings-src"
patch -d "$src" -p1 --batch --forward < "$p/gsettings-cross.patch"
cat > "$work/moc-wrapper" <<WRAPPER
#!/bin/sh
export LD_LIBRARY_PATH="$host/usr/lib/x86_64-linux-gnu"
exec "$host/usr/lib/qt5/bin/moc" "\$@"
WRAPPER
chmod +x "$work/moc-wrapper"
[[ $("$work/moc-wrapper" -v 2>&1) == "moc 5.15.19" ]]
grep -q '^#define Q_MOC_OUTPUT_REVISION 67$' "$sys/usr/include/qt/QtCore/qobjectdefs.h"
cat > "$work/qt-cross.cmake" <<MOC
find_package(Qt5Core REQUIRED)
set_property(TARGET Qt5::moc PROPERTY IMPORTED_LOCATION "$work/moc-wrapper")
set_property(TARGET Qt::moc PROPERTY IMPORTED_LOCATION "$work/moc-wrapper")
MOC
i="$gcc/lib/gcc-cross/aarch64-linux-gnu/14/include";j="$gcc/aarch64-linux-gnu/include/c++/14"
b="-B$binutils/aarch64-linux-gnu/bin/ -B$sys/usr/lib/ -ffile-prefix-map=$src=/usr/src/gsettings-qt-1.1.1 -ffile-prefix-map=$work=/build/gsettings-qt"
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
set(CMAKE_SHARED_LINKER_FLAGS_INIT "-L$sys/usr/lib -Wl,-t,-rpath-link,$sys/usr/lib,-z,defs")
set(CMAKE_MODULE_LINKER_FLAGS_INIT "-L$sys/usr/lib -Wl,-t,-rpath-link,$sys/usr/lib,-z,defs")
TOOLCHAIN
export LD_LIBRARY_PATH="$binutils/lib/x86_64-linux-gnu:$gcc/lib/x86_64-linux-gnu"
export PKG_CONFIG_SYSROOT_DIR="$sys" PKG_CONFIG_LIBDIR="$sys/usr/lib/pkgconfig:$sys/usr/share/pkgconfig:$sys/opt/lomiri-rodin/lib/pkgconfig" PKG_CONFIG_PATH=
export SOURCE_DATE_EPOCH=1798675200
"$cmake" -S "$src" -B "$work/gsettings-build" -DCMAKE_TOOLCHAIN_FILE="$work/toolchain.cmake" \
  "-DCMAKE_PROJECT_INCLUDE=$work/qt-cross.cmake" -DCMAKE_BUILD_TYPE=Release -DCMAKE_SKIP_RPATH=ON \
  -DBUILD_TESTING=OFF -DENABLE_QT6=OFF -DCMAKE_INSTALL_PREFIX=/opt/lomiri-rodin -DCMAKE_INSTALL_LIBDIR=lib
"$cmake" --build "$work/gsettings-build" --parallel 2 | tee "$work/link-trace.txt"
for lib in libQt5Core.so.5.15.19 libQt5Qml.so.5.15.19 libgio-2.0.so libstdc++.so libc.so.6; do
    grep -Fx "$sys/usr/lib/$lib" "$work/link-trace.txt"
done
DESTDIR="$staged" "$cmake" --install "$work/gsettings-build"
cp -a "$staged/opt" "$sys/"
pkg-config --modversion gsettings-qt Qt5Core Qt5Qml
mkdir -p "$prefix/qa"
"$gcc/bin/aarch64-linux-gnu-g++-14" $cx --sysroot="$sys" -std=c++17 -fPIC -Werror \
    $(pkg-config --cflags gsettings-qt Qt5Core) "$p/gsettings-probe.cpp" \
    -L"$sys/usr/lib" $(pkg-config --libs gsettings-qt Qt5Core) \
    -Wl,-rpath-link,"$sys/usr/lib",-rpath-link,"$sys/opt/lomiri-rodin/lib" \
    -o "$prefix/qa/gsettings-probe-arm64"
python3 "$p/../check.py" stage "$staged"
python3 "$p/../cross-deviceinfo/elf-audit.py" "$staged" "$sys" \
    --file lib/libgsettings-qt.so.1.0.0 --file lib/qt5/qml/GSettings/libGSettingsQmlPlugin.so \
    --file qa/gsettings-probe-arm64 --pinned-sysroot-runpaths "$p/pinned-runpaths.json" > "$work/elf-audit.json"
