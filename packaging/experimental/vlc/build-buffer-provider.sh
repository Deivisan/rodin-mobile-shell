#!/bin/bash
set -euo pipefail
[[ $# == 4 ]] || { echo 'usage: $0 VLC3_SHM_SOURCE_FILE TARGET_SDK TARGET_WAYLAND_LIBDIR OUTPUT'; exit 2; }
source_file=$(realpath -e "$1")
sdk=$(realpath -e "$2")
lib=$(realpath -e "$3")
out=$(realpath -m "$4")
repo=$(cd -- "$(dirname -- "$0")/../../.." && pwd)
mkdir -p -- "$out"/{gen,includes,link}
check(){ echo "$1  $2" | sha256sum -c -; }
check 12de0ca64c46cc55467ad6ef3a7369cbcffaba403ce809cbbfeb524de1978105 "$source_file"
check 140f133966e2190b13e37346a2c8b0a8a43ffdb6ff2c6cf1ba04204313e09cf1 "$sdk/lib/libvlccore.so.9.0.1"
check 78366e253e229088aff269b508f726665673b6e3862173eb0ce7c9c205d7d94d "$sdk/include/vlc/plugins/vlc_common.h"
check 814e6654e0f732d2903c848121af0593184b645eba68f6d64b89444ab445fe11 "$sdk/include/vlc/plugins/vlc_plugin.h"
cp -- "$source_file" "$out/rodin-wl-shm.c"
patch --batch --forward "$out/rodin-wl-shm.c" "$repo/patches/vlc/0002-vlc3-wl-shm-buffer-release-ownership.patch"
python -B "$repo/tests/vlc-shm-buffer-ownership.py" "$out/rodin-wl-shm.c"
xml=/usr/share/wayland-protocols/stable/viewporter/viewporter.xml
check dcb12279a03746301fe490aaed4b38a403485a925abfce2ccfceb644e104fe71 "$xml"
wayland-scanner client-header "$xml" "$out/gen/viewporter-client-protocol.h"
wayland-scanner private-code "$xml" "$out/gen/viewporter-protocol.c"
for h in wayland-client.h wayland-client-core.h wayland-client-protocol.h wayland-util.h wayland-version.h; do
 ln -sfn "/usr/include/$h" "$out/includes/$h"
done
ln -sfn "$sdk/lib/libvlccore.so.9.0.1" "$out/link/libvlccore.so"
ln -sfn "$lib/libwayland-client.so.0" "$out/link/libwayland-client.so"
cd -- "$out"
aarch64-linux-gnu-gcc -DNDEBUG -D_GNU_SOURCE -D__PLUGIN__ -DMODULE_STRING='"rodin_wl_shm"' '-DN_(x)=x' '-D_(x)=x' -O2 -Wall -Wextra -Werror -fPIC -fvisibility=hidden -shared -I"$sdk/include/vlc/plugins" -I"$out/includes" -I"$out/gen" rodin-wl-shm.c gen/viewporter-protocol.c -L"$out/link" -Wl,-rpath-link,"$lib" -Wl,-z,defs -lvlccore -lwayland-client -o "$out/librodin_wl_shm_plugin.so"
readelf -h "$out/librodin_wl_shm_plugin.so" | grep 'AArch64'
nm -D "$out/librodin_wl_shm_plugin.so" | grep ' T vlc_entry__3_0_0f$'
sha256sum "$out/librodin_wl_shm_plugin.so"
