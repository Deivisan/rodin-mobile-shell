#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# QtSensors core only. No backend, no device probing, no global Qt installation.
set -euo pipefail
input=$(realpath "${1:?verified qtsensors-opensource-src}")
sys=$(realpath "${2:?ALARM Qt5 sysroot}")
gcc=$(realpath "${3:?Debian cross GCC usr}")
binutils=$(realpath "${4:?Debian cross binutils usr}")
host=$(realpath "${5:?GSettings verified host moc root}")
archive=$(realpath "${6:?pinned Debian host qmake .deb}")
work=$(realpath "${7:?empty private workdir}")
p=$(cd -- "$(dirname -- "$0")" && pwd)
cmake=${CMAKE:-cmake}
[[ $(uname -m) == x86_64 && -d $work && -z "$(ls -A "$work")" && $work != / ]]
[[ $(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["version"])' "$input/.rodin-source-receipt.json") == 5.15.19-2 ]]
echo "464b2a547bf3d1d912c44ef1a4adaaf4d0092d9a385e9b006d865b1e26099465  $archive" | sha256sum -c
echo "c2e0404e82c8dbde0037328c8dacdeed5c437f7569adbe5f8974b9814b572444  $host/usr/lib/qt5/bin/moc" | sha256sum -c
mkdir -p "$work/hosttools" "$work/bin" "$work/build"
dpkg-deb -x "$archive" "$work/hosttools"
echo "1a4c1e8afcab940d99c95ba230755483d238457e602c7c52dc1a2c9560a8acc5  $work/hosttools/usr/lib/qt5/bin/qmake" | sha256sum -c
cp -a "$input" "$work/source"
cp -a "$sys/usr/lib/qt/mkspecs" "$work/mkspecs"
cat > "$work/qt.conf" <<QTC
[Paths]
Prefix=/usr
Headers=include/qt
Libraries=lib
ArchData=lib/qt
Data=share/qt
Binaries=bin
LibraryExecutables=lib/qt/libexec
HostPrefix=$work
HostBinaries=bin
HostData=.
HostLibraries=lib
Sysroot=$sys
SysrootifyPrefix=true
QTC
cat > "$work/bin/qmake" <<QMAKE
#!/bin/sh
exec "$work/hosttools/usr/lib/qt5/bin/qmake" -qtconf "$work/qt.conf" "\$@"
QMAKE
cat > "$work/bin/moc" <<MOC
#!/bin/sh
export LD_LIBRARY_PATH="$host/usr/lib/x86_64-linux-gnu"
exec "$host/usr/lib/qt5/bin/moc" "\$@"
MOC
chmod +x "$work/bin/qmake" "$work/bin/moc"
ln -s "$sys/usr/bin/syncqt.pl" "$work/bin/syncqt.pl"
[[ $("$work/bin/moc" -v 2>&1) == "moc 5.15.19" ]]
[[ $("$work/hosttools/usr/lib/qt5/bin/qmake" -query -qtconf "$work/qt.conf" QT_VERSION) == 5.15.19 ]]
i="$gcc/lib/gcc-cross/aarch64-linux-gnu/14/include";j="$gcc/aarch64-linux-gnu/include/c++/14"
b="-B$binutils/aarch64-linux-gnu/bin/ -B$sys/usr/lib/"
spec="$work/mkspecs/rodin-alarm-g++"
mkdir "$spec"
cat > "$spec/qmake.conf" <<SPEC
MAKEFILE_GENERATOR = UNIX
CONFIG += incremental
QMAKE_INCREMENTAL_STYLE = sublib
include(../common/linux.conf)
include(../common/gcc-base-unix.conf)
include(../common/g++-unix.conf)
QMAKE_CC = $gcc/bin/aarch64-linux-gnu-gcc-14
QMAKE_CXX = $gcc/bin/aarch64-linux-gnu-g++-14
QMAKE_LINK = $gcc/bin/aarch64-linux-gnu-g++-14
QMAKE_LINK_SHLIB = $gcc/bin/aarch64-linux-gnu-g++-14
QMAKE_AR = $binutils/aarch64-linux-gnu/bin/ar cqs
QMAKE_NM = $binutils/aarch64-linux-gnu/bin/nm -P
QMAKE_STRIP = $binutils/aarch64-linux-gnu/bin/strip
QMAKE_CFLAGS += $b --sysroot=$sys -nostdinc -isystem $i -isystem $sys/usr/include
QMAKE_CXXFLAGS += $b --sysroot=$sys -nostdinc -nostdinc++ -isystem $i -isystem $j -isystem $j/aarch64-linux-gnu -isystem $j/backward -isystem $sys/usr/include
QMAKE_LFLAGS += $b --sysroot=$sys -L$sys/usr/lib -Wl,-rpath-link,$sys/usr/lib
QMAKE_MOC = $work/bin/moc
load(qt_config)
SPEC
printf '#include "../linux-g++/qplatformdefs.h"\n' > "$spec/qplatformdefs.h"
export LD_LIBRARY_PATH="$binutils/lib/x86_64-linux-gnu:$gcc/lib/x86_64-linux-gnu"
export PKG_CONFIG_SYSROOT_DIR="$sys" PKG_CONFIG_LIBDIR="$sys/usr/lib/pkgconfig:$sys/usr/share/pkgconfig" PKG_CONFIG_PATH=
export SOURCE_DATE_EPOCH=1798675200
cd "$work/build"
"$work/bin/qmake" -spec "$spec" "$work/source/qtsensors.pro" CONFIG+=release QT_BUILD_PARTS=libs
make -j2 sub-src-qmake_all
make -C src -j2 sub-sensors | tee "$work/core-build.log"
make -C src/sensors -j2 INSTALL_ROOT="$work/install" install
# Upstream qmake install paths are sysrooted. Relocate only module-owned files.
installed="$work/install$sys/usr"; staged="$work/staged"; prefix="$staged/opt/lomiri-rodin"
mkdir -p "$prefix/lib/pkgconfig" "$prefix/lib/cmake" "$prefix/include/qt"
cp -a "$installed/lib"/libQt5Sensors.so* "$prefix/lib/"
cp -a "$installed/lib/cmake/Qt5Sensors" "$prefix/lib/cmake/"
cp -a "$installed/include/qt/QtSensors" "$prefix/include/qt/"
python3 "$p/relocate-pc.py" "$installed/lib/pkgconfig/Qt5Sensors.pc" "$prefix/lib/pkgconfig/Qt5Sensors.pc" "$sys"
cat > "$work/probe-toolchain.cmake" <<TOOLCHAIN
set(CMAKE_SYSTEM_NAME Linux)
set(CMAKE_SYSTEM_PROCESSOR aarch64)
set(CMAKE_SYSROOT "$sys")
set(CMAKE_FIND_ROOT_PATH "$sys")
set(CMAKE_CXX_COMPILER "$gcc/bin/aarch64-linux-gnu-g++-14")
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)
set(CMAKE_CXX_FLAGS_INIT "$b -nostdinc -nostdinc++ -isystem $i -isystem $j -isystem $j/aarch64-linux-gnu -isystem $j/backward -isystem $sys/usr/include")
set(CMAKE_EXE_LINKER_FLAGS_INIT "-L$sys/usr/lib -Wl,-t,-rpath-link,$sys/usr/lib")
TOOLCHAIN
"$cmake" -S "$p/probe" -B "$work/probe-build" -DCMAKE_TOOLCHAIN_FILE="$work/probe-toolchain.cmake" \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_SKIP_RPATH=ON "-DQt5Sensors_DIR=$prefix/lib/cmake/Qt5Sensors"
"$cmake" --build "$work/probe-build" --parallel 2 | tee "$work/probe-link.log"
mkdir "$prefix/qa"
cp "$work/probe-build/qtsensors-probe-arm64" "$prefix/qa/"
python3 "$p/../check.py" stage "$staged"
python3 "$p/../cross-deviceinfo/elf-audit.py" "$staged" "$sys" \
    --file lib/libQt5Sensors.so.5.15.19 --file qa/qtsensors-probe-arm64 > "$work/elf-audit.json"
