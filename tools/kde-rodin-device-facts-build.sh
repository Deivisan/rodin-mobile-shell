#!/usr/bin/env bash
# Source-only preparation or one ARM64 KCM target. No live install.
set -euo pipefail
[[ $# -ge 2 && $# -le 3 ]] || { echo 'usage: kde-rodin-device-facts-build.sh KINFOCENTER_CHECKOUT NEW_DIRECTORY [--build-aarch64]' >&2; exit 2; }
src=$(realpath -- "$1"); out=$(realpath -m -- "$2"); mode=${3:-}
[[ -z $mode || $mode == --build-aarch64 ]] || exit 2
[[ -z $mode || $(uname -m) == aarch64 ]] || { echo 'ARM64 runner required.' >&2; exit 2; }
pin=d3896473584bce73b3de3db8d4aab691342b8a80
repo=$(realpath -- "$(dirname -- "$0")/..")
[[ -d $(dirname -- "$out") && ! -e $out && ! -L $out && $out != "$src" && $out != "$src/"* ]]
git -C "$src" cat-file -e "$pin^{commit}"
mkdir -m700 -- "$out" "$out/source"
git -C "$src" archive "$pin" | tar -x -C "$out/source"
change=$repo/patches/kinfocenter/0001-rodin-device-facts.patch
(cd "$out/source"; patch --batch --dry-run -p1 --fuzz=0 <"$change" >/dev/null
    patch --batch -p1 --fuzz=0 <"$change" >/dev/null)
printf 'source=%s\npatch_sha256=%s\n' "$pin" "$(sha256sum "$change" | cut -d' ' -f1)" >"$out/BUILDINFO"
if [[ $mode == --build-aarch64 ]]; then
    cmake -S "$out/source" -B "$out/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr -DBUILD_TESTING=OFF
    cmake --build "$out/build" --target kcm_about-distro --parallel "${RODIN_BUILD_JOBS:-2}"
    plugin=$(find "$out/build" -type f -name kcm_about-distro.so -print)
    [[ -n $plugin && $plugin != *$'\n'* ]]
    readelf -h "$plugin" | grep -q 'Machine:.*AArch64'
    install -Dm755 "$plugin" "$out/candidate/usr/lib/qt6/plugins/plasma/kcms/kcm_about-distro.so"
    (cd "$out/candidate"; sha256sum usr/lib/qt6/plugins/plasma/kcms/kcm_about-distro.so) >"$out/FILES.sha256"
else
    echo 'Prepared sources only; no ARM64 or physical proof.'
fi
