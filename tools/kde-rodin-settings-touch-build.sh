#!/usr/bin/env bash
# Prepare an offline, pinned source tree. Optionally build the single executable on
# an aarch64 ALARM build host, NEVER install or run it against the live handset.
set -euo pipefail
[[ $# -ge 2 && $# -le 3 ]] || { echo 'usage: kde-rodin-settings-touch-build.sh PLASMA_SETTINGS_CHECKOUT NEW_DIRECTORY [--build-aarch64]' >&2; exit 2; }
src=$(realpath -- "$1"); out=$(realpath -m -- "$2"); mode=${3:-}
[[ -z $mode || $mode == --build-aarch64 ]] || exit 2
[[ -z $mode || $(uname -m) == aarch64 ]] || { echo 'ARM64 build host required; no host-architecture binary produced.' >&2; exit 2; }
pin=cad1ef84a6780464fa2aa589667904821f9d3979
repo=$(realpath -- "$(dirname -- "$0")/..")
[[ -d $(dirname -- "$out") && ! -e $out && ! -L $out && $out != "$src" && $out != "$src/"* ]]
git -C "$src" cat-file -e "$pin^{commit}"
mkdir -m700 -- "$out"
mkdir -m700 -- "$out/source"
# Export the pinned revision, never uncommitted files or an adjacent team's work.
git -C "$src" archive "$pin" | tar -x -C "$out/source"
change=$repo/patches/plasma-settings/0001-rodin-settings-touch-targets.patch
(cd "$out/source"; patch --batch --dry-run -p1 --fuzz=0 <"$change" >/dev/null
    patch --batch -p1 --fuzz=0 <"$change" >/dev/null)
grep -q 'readonly property real rodinTouchTarget:' "$out/source/src/qml/Main.qml"
printf 'source=%s\n' "$pin" >"$out/BUILDINFO"
sha256sum "$change" | cut -d' ' -f1 >>"$out/BUILDINFO"
if [[ $mode == --build-aarch64 ]]; then
    cmake -S "$out/source" -B "$out/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF
    cmake --build "$out/build" --target plasma-settings --parallel "${RODIN_BUILD_JOBS:-2}"
    exe=$(find "$out/build" -type f -name plasma-settings -perm /111 -print)
    [[ -n $exe && $exe != *$'\n'* ]]
    readelf -h "$exe" | grep -q 'Machine:.*AArch64'
    install -Dm755 "$exe" "$out/candidate/usr/bin/plasma-settings"
    (cd "$out/candidate" && sha256sum usr/bin/plasma-settings) >>"$out/BUILDINFO"
else
    echo 'Prepared sources only; no ARM64 candidate generated.'
fi
