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
pull aquamarine "$a" aq; pull Hyprland "$h" hypr
git -C hypr submodule update --init --recursive --depth 1
for group in 'aq aquamarine' 'hypr hyprland'; do read -r dst src <<< "$group"
 git -C "$dst" apply --check "$root/packaging/omarchy-native/$src.patch"
 git -C "$dst" apply "$root/packaging/omarchy-native/$src.patch"
done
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
cmake -S hypr -B hypr-build "${args[@]}" -DNO_XWAYLAND=ON -DNO_UWSM=ON -DWITH_TESTS=OFF -DBUILD_TESTING=OFF
cmake --build hypr-build --target Hyprland --parallel 3
install -m755 hypr-build/Hyprland "$bindir/Hyprland"; strip --strip-unneeded "$bindir/Hyprland"
cd "$root/dist"
for p in usr/bin/Hyprland "$(readlink -f usr/lib/libaquamarine.so)"; do
 readelf -h "$p" | grep -Eq 'Machine:.*AArch64'
 ldd "$p" > deps.tmp; ! grep -q 'not found' deps.tmp || { cat deps.tmp; exit 3; }
 readelf -d "$p" | grep -E 'NEEDED|SONAME' >> ABI.txt
done
rm deps.tmp
pacman -Q | sort > build-packages.txt
printf 'aquamarine=%s\nhyprland=%s\npatch_commit=%s\n' "$a" "$h" "$GITHUB_SHA" > sources.txt
find usr -type f -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
# Preserve the shared-library symlinks. No automatic deploy or host package installation.
tar --sort=name --owner=0 --group=0 -I 'zstd -3 -T1' -cf omarchy-nested-aarch64.tar.zst usr ABI.txt build-packages.txt sources.txt SHA256SUMS
sha256sum omarchy-nested-aarch64.tar.zst > bundle.sha256
