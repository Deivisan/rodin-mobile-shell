#!/usr/bin/env bash
# Build in a disposable, native ARM64 Actions container only. No target access.
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true && $(uname -m) == aarch64 ]]
root=$(pwd -P); bindir="$root/dist/usr/bin"; libdir="$root/dist/usr/lib"
mkdir -p "$bindir" "$libdir"
a=b77d67648336223a6c8fb88844ae316e7b72b574
h=11cbc6c577b84ffb1edf4df3fc5b6128c3ae6947
build=$(mktemp -d);cd "$build"
pull(){ local repo=$1 pin=$2 dst=$3
 git init -q "$dst"; git -C "$dst" remote add origin "https://github.com/hyprwm/$repo.git"
 git -C "$dst" fetch -q --depth=1 origin "$pin"; git -C "$dst" checkout -q --detach FETCH_HEAD
 [[ $(git -C "$dst" rev-parse HEAD) == "$pin" ]]
}
# Only the Aquamarine default-size patch changed. Never rebuild the already proven Hyprland binary.
[[ "$(sha256sum "$root/packaging/omarchy-native/hyprland.patch" | awk '{print $1}')" == 4525a089752a855e6a608938398ad760f8e6efb2971bb3e786cc363c88dbc79c ]]
baseline="$root/baseline/omarchy-nested-aarch64.tar.zst"
[[ "$(sha256sum "$baseline" | awk '{print $1}')" == a53714086f33548c33661cdae8bc4f8d19fcc702dcc5c6ecf241f87421bf47a1 ]]
tar --zstd -xOf "$baseline" usr/bin/Hyprland >"$bindir/Hyprland"
chmod 755 "$bindir/Hyprland"
[[ "$(sha256sum "$bindir/Hyprland" | awk '{print $1}')" == 3ddcd664c9e2877d9c988dab62cef0cb3d852b4acefc844a38b4ed796ec50b0b ]]
pull aquamarine "$a" aq
git -C aq apply --check "$root/packaging/omarchy-native/aquamarine.patch"
git -C aq apply "$root/packaging/omarchy-native/aquamarine.patch"
c++ -std=c++23 -Wall -Wextra -Werror -I aq/src/backend "$root/packaging/omarchy-native/test-initial-size.cpp" -o size-test
./size-test
echo "17/17 size contract cases PASS"
args=(-G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DCMAKE_CXX_COMPILER_LAUNCHER=ccache)
cmake -S aq -B aq-build "${args[@]}"
cmake --build aq-build --parallel 3; cmake --install aq-build # root of the disposable CI container
lib=libaquamarine.so
while :; do
 [[ "$lib" =~ ^libaquamarine\.so(\.[0-9]+)*$ && -e /usr/lib/$lib ]]
 cp -a "/usr/lib/$lib" "$libdir/"
 [[ -L /usr/lib/$lib ]] || break
 lib=$(readlink "/usr/lib/$lib")
done
cd "$root/dist"
for p in usr/bin/Hyprland "$(readlink -f usr/lib/libaquamarine.so)"; do
 readelf -h "$p" | grep -Eq 'Machine:.*AArch64'
 LD_LIBRARY_PATH="$libdir" ldd "$p" > deps.tmp; ! grep -q 'not found' deps.tmp || { cat deps.tmp; exit 3; }
 readelf -d "$p" | grep -E 'NEEDED|SONAME' >> ABI.txt
done
rm deps.tmp
pacman -Q | sort > build-packages.txt
printf 'aquamarine=%s\nhyprland=%s\npatch_commit=%s\n' "$a" "$h" "$GITHUB_SHA" > sources.txt
printf 'hyprland_binary_run=52890187492\nhyprland_binary_commit=52d20c26721c2cdf2277dbfeb7b5fb90a70c30a6\n' >> sources.txt
find usr -type f -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
# Preserve the shared-library symlinks. No automatic deploy or host package installation.
tar --sort=name --owner=0 --group=0 -I 'zstd -3 -T1' -cf omarchy-nested-aarch64.tar.zst usr ABI.txt build-packages.txt sources.txt SHA256SUMS
sha256sum omarchy-nested-aarch64.tar.zst > bundle.sha256
