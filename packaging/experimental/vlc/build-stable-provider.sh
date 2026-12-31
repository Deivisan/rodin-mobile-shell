#!/bin/bash
# Small app-only crossbuild; does not install or access the phone. The SDK is the
# extracted target libvlc package with the exact ABI and Wayland libs.
set -euo pipefail
[[ $# == 4 ]] || { echo 'usage: $0 VLC3_SOURCE_FILE TARGET_SDK TARGET_WAYLAND_LIBDIR OUTPUT'; exit 2; }
source_file=$(realpath -e "$1")
sdk=$(realpath -e "$2")
lib=$(realpath -e "$3")
out=$(realpath -m "$4")
repo=$(cd -- "$(dirname -- "$0")/../../.." && pwd)
mkdir -p -- "$out"/{gen,includes,link}
check(){ echo "$1  $2" | sha256sum -c -; }
check 2c59d9c9263bc55351a5d120f5d8390c9987b802fcfd6c308dfcef66d269678f "$source_file"
check 140f133966e2190b13e37346a2c8b0a8a43ffdb6ff2c6cf1ba04204313e09cf1 "$sdk/lib/libvlccore.so.9.0.1"
check 78366e253e229088aff269b508f726665673b6e3862173eb0ce7c9c205d7d94d "$sdk/include/vlc/plugins/vlc_common.h"
check 814e6654e0f732d2903c848121af0593184b645eba68f6d64b89444ab445fe11 "$sdk/include/vlc/plugins/vlc_plugin.h"
check c82fd99056feaca925dcdfaaad6cc39f5dc1a3d89869af4da5c0e8d3c26445aa "$sdk/include/vlc/plugins/vlc_vout_window.h"
cp -- "$source_file" "$out/rodin-xdg-stable.c"
patch --batch --forward "$out/rodin-xdg-stable.c" "$repo/patches/vlc/0001-vlc3-stable-xdg-wm-base-provider.patch"
z=/usr/share/wayland-protocols
check 8cd3980d0783e1f55d12901ac51533204af71487cc4dc69ee00bb7096647d9de "$z/stable/xdg-shell/xdg-shell.xml"
check 68753c4a85a28659e3aa1fe0f138329a8bf3dff0b4789f4663a2c7fedbfecf2f "$z/unstable/xdg-decoration/xdg-decoration-unstable-v1.xml"
for p in xdg-shell xdg-decoration; do
 if [[ "$p" == xdg-shell ]]; then xml="$z/stable/xdg-shell/xdg-shell.xml"; else xml="$z/unstable/xdg-decoration/xdg-decoration-unstable-v1.xml"; fi
 wayland-scanner client-header "$xml" "$out/gen/$p-client-protocol.h"
 wayland-scanner private-code "$xml" "$out/gen/$p-protocol.c"
done
for h in wayland-client.h wayland-client-core.h wayland-client-protocol.h wayland-util.h wayland-version.h; do
 ln -sfn "/usr/include/$h" "$out/includes/$h"
done
ln -sfn "$sdk/lib/libvlccore.so.9.0.1" "$out/link/libvlccore.so"
ln -sfn "$lib/libwayland-client.so.0" "$out/link/libwayland-client.so"
cd -- "$out"
aarch64-linux-gnu-gcc -D_GNU_SOURCE -D__PLUGIN__ -DMODULE_STRING='"rodin_xdg_stable"' '-DN_(x)=x' '-D_(x)=x' -O2 -Wall -Wextra -Werror -fPIC -fvisibility=hidden -shared -I"$sdk/include/vlc/plugins" -I"$out/includes" -I"$out/gen" rodin-xdg-stable.c gen/xdg-decoration-protocol.c gen/xdg-shell-protocol.c -L"$out/link" -Wl,-rpath-link,"$lib" -Wl,-z,defs -lvlccore -lwayland-client -o "$out/librodin_xdg_stable_plugin.so"
readelf -h "$out/librodin_xdg_stable_plugin.so" | grep 'AArch64'
nm -D "$out/librodin_xdg_stable_plugin.so" | grep ' T vlc_entry__3_0_0f$'
sha256sum "$out/librodin_xdg_stable_plugin.so"
