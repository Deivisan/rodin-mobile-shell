#!/usr/bin/env bash
# Pin a KCM source snapshot in a private directory; optional AArch64 builder only.
set -euo pipefail
[[ $# -ge 2 && $# -le 3 ]] || { echo 'usage: kde-rodin-navigation-build.sh PLASMA_MOBILE_CHECKOUT NEW_DIRECTORY [--build-aarch64]' >&2; exit 2; }
src=$(realpath -- "$1"); out=$(realpath -m -- "$2"); mode=${3:-}
[[ -z $mode || $mode == --build-aarch64 ]] || exit 2
[[ -z $mode || $(uname -m) == aarch64 ]] || { echo 'ARM64 builder required.' >&2; exit 2; }
pin=31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0
repo=$(realpath -- "$(dirname -- "$0")/..")
[[ -d $(dirname -- "$out") && ! -e $out && ! -L $out && $out != "$src" && $out != "$src/"* ]]
git -C "$src" cat-file -e "$pin^{commit}"
mkdir -m700 -- "$out" "$out/source"
git -C "$src" archive "$pin" | tar -x -C "$out/source"
change=$repo/patches/plasma-mobile/0006-navigation-raster-tutorial.patch
(cd "$out/source"; patch --batch --dry-run -p1 --fuzz=0 <"$change" >/dev/null
    patch --batch -p1 --fuzz=0 <"$change" >/dev/null)
printf 'source=%s\npatch_sha256=%s\n' "$pin" "$(sha256sum "$change" | cut -d' ' -f1)" >"$out/BUILDINFO"
(cd "$out/source/kcms/navigation/ui"; sha256sum images/*.png images/*.license) >"$out/ASSETS.sha256"
if [[ $mode == --build-aarch64 ]]; then
    cmake -S "$out/source" -B "$out/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr -DBUILD_TESTING=OFF
    cmake --build "$out/build" --target kcm_navigation --parallel "${RODIN_BUILD_JOBS:-2}"
    # Do not install the rest of Plasma Mobile or anything in the live root.
    DESTDIR="$out/candidate" cmake --install "$out/build/kcms/navigation"
    plugin=$(find "$out/candidate" -type f -name kcm_navigation.so -print)
    [[ -n $plugin && $plugin != *$'\n'* ]]
    readelf -h "$plugin" | grep -q 'Machine:.*AArch64'
    # Carry upstream image attribution beside the artifact, whether images are
    # embedded in QRC or installed by the target's KCMUtils version.
    mkdir "$out/licenses"
    cp "$out/source/kcms/navigation/ui/images/"*.license "$out/licenses/"
    cp "$out/source/LICENSES/CC-BY-SA-4.0.txt" "$out/licenses/"
    (cd "$out/candidate"; find . -type f -print0 | sort -z | xargs -0 sha256sum) >"$out/FILES.sha256"
else
    echo 'Prepared source only; not a KCM binary or DSI evidence.'
fi
