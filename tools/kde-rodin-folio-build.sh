#!/usr/bin/env bash
# Prepare only the exact Folio source snapshot; optional ARM64 build in a new private stage.
set -euo pipefail
[[ $# -ge 2 && $# -le 3 ]] || { echo 'usage: kde-rodin-folio-build.sh PLASMA_MOBILE_CHECKOUT NEW_DIRECTORY [--build-aarch64]' >&2; exit 2; }
src=$(realpath -- "$1"); out=$(realpath -m -- "$2"); mode=${3:-}
[[ -z $mode || $mode == --build-aarch64 ]] || exit 2
[[ -z $mode || $(uname -m) == aarch64 ]] || { echo 'ARM64 builder required.' >&2; exit 2; }
pin=31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0
repo=$(realpath -- "$(dirname -- "$0")/..")
[[ -d $(dirname -- "$out") && ! -e $out && ! -L $out && $out != "$src" && $out != "$src/"* ]]
git -C "$src" cat-file -e "$pin^{commit}"
mkdir -m700 -- "$out" "$out/source"
git -C "$src" archive "$pin" | tar -x -C "$out/source"
change=$repo/patches/plasma-mobile/0007-folio-handset-drawer.patch
(cd "$out/source"; patch --batch --dry-run -p1 --fuzz=0 <"$change" >/dev/null
    patch --batch -p1 --fuzz=0 <"$change" >/dev/null)
printf 'source=%s\npatch_sha256=%s\n' "$pin" "$(sha256sum "$change" | cut -d' ' -f1)" >"$out/BUILDINFO"
if [[ $mode == --build-aarch64 ]]; then
    cmake -S "$out/source" -B "$out/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr -DBUILD_TESTING=OFF
    cmake --build "$out/build" --target org.kde.plasma.mobile.homescreen.folio --parallel "${RODIN_BUILD_JOBS:-2}"
    DESTDIR="$out/candidate" cmake --install "$out/build/containments/homescreens/folio"
    mapfile -t libs < <(find "$out/candidate" -type f -name '*.so' -print)
    (( ${#libs[@]} >= 1 ))
    for lib in "${libs[@]}"; do readelf -h "$lib" | grep -q 'Machine:.*AArch64'; done
    (cd "$out/candidate"; find . -type f -print0 | sort -z | xargs -0 sha256sum) >"$out/FILES.sha256"
else
    echo 'Prepared source only; not a target binary or DSI evidence.'
fi
