#!/usr/bin/env bash
# This extracts named regular files only, never installs an RPM or runs scriptlets.
set -eu
test $# = 2 || { echo 'usage: prepare_free_probe.sh ABS_VERIFIED_RPMS ABS_NEW_DIR' >&2; exit 2; }
r=$(realpath "$1"); dest=$(realpath -m "$2"); here=$(dirname "$(realpath "$0")")
# These are the payload hashes in the pinned, signed 5.2.0.22 primary catalog.
(cd "$r" && sha256sum --check --strict "$here/free_rpms.sha256")
mkdir -m 700 "$dest" "$dest/lib" "$dest/inspect" "$dest/include"
file_of() { bsdtar -xOf "$r/$1.rpm" "./$2" > "$dest/$3"; test -s "$dest/$3"; }
file_of glibc lib/ld-linux-aarch64.so.1 lib/ld-linux-aarch64.so.1
file_of glibc lib64/libc.so.6 lib/libc.so.6
file_of glibc lib64/libm.so.6 lib/libm.so.6
file_of libffi usr/lib64/libffi.so.8.1.4 lib/libffi.so.8
file_of wayland usr/lib64/libwayland-client.so.0.24.0 lib/libwayland-client.so.0
file_of wayland usr/lib64/libwayland-server.so.0.24.0 lib/libwayland-server.so.0
file_of lipstick-qt5-simplecompositor usr/bin/simplecompositor inspect/simplecompositor
file_of lipstick-qt5 usr/lib64/liblipstick-qt5.so.0.37.6 inspect/liblipstick-qt5.so.0
file_of lipstick-qt5-simplecompositor usr/share/lipstick/simplecompositor/simplecompositor.qml inspect/simplecompositor.qml
chmod 755 "$dest/lib/ld-linux-aarch64.so.1"
cp /usr/include/wayland*.h "$dest/include/"
aarch64-linux-gnu-gcc -O2 -Wall -Wextra -Werror -I"$dest/include" "$here/free_wayland_probe.c" -L"$dest/lib" -Wl,-rpath-link,"$dest/lib" -Wl,--no-as-needed -l:libwayland-client.so.0 -l:libwayland-server.so.0 -o "$dest/probe"
readelf -h "$dest/probe" | grep AArch64
