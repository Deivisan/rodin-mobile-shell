#!/usr/bin/env bash
# Pinned Colors KCM only, never install to the live root. Full build on ARM64 CI.
set -euo pipefail
[[ $# -ge 2 && $# -le 3 ]] || { echo 'usage: kde-rodin-colors-build.sh PLASMA_WORKSPACE_CHECKOUT NEW_DIRECTORY [--build-aarch64]' >&2; exit 2; }
src=$(realpath -- "$1"); out=$(realpath -m -- "$2"); mode=${3:-}
[[ -z $mode || $mode == --build-aarch64 ]] || exit 2
[[ -z $mode || $(uname -m) == aarch64 ]] || { echo 'ARM64 build host required.' >&2; exit 2; }
pin=11d97cc50dbfdbaead5b41d2145e26e1e4735d6f
repo=$(realpath -- "$(dirname -- "$0")/..")
[[ -d $(dirname -- "$out") && ! -e $out && ! -L $out && $out != "$src" && $out != "$src/"* ]]
git -C "$src" cat-file -e "$pin^{commit}"
mkdir -m700 -- "$out" "$out/source"
git -C "$src" archive "$pin" | tar -x -C "$out/source"
change=$repo/patches/plasma-workspace/0001-colors-handset-touch-targets.patch
(cd "$out/source"
    printf '%s\n' 'c62b614f1fa6da2a385b2c9bc2b0f6998ddf59bed3e7ef1860ddf1bd080367aa  kcms/colors/ui/AccentColorUI.qml' 'e896d12081846dfe250309488a776d5f8fc6336cf9eb4ef744a6e7c9aa071ac2  kcms/colors/ui/main.qml' | sha256sum -c -
    patch --batch --dry-run -p1 --fuzz=0 <"$change" >/dev/null
    patch --batch -p1 --fuzz=0 <"$change" >/dev/null)
printf 'source=%s\npatch_sha256=%s\n' "$pin" "$(sha256sum "$change" | cut -d' ' -f1)" >"$out/BUILDINFO"
if [[ $mode == --build-aarch64 ]]; then
    cmake -S "$out/source" -B "$out/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr -DBUILD_TESTING=OFF
    cmake --build "$out/build" --target kcm_colors --parallel "${RODIN_BUILD_JOBS:-2}"
    plugin=$(find "$out/build" -type f -name kcm_colors.so -print)
    [[ -n $plugin && $plugin != *$'\n'* ]]
    readelf -h "$plugin" | grep -q 'Machine:.*AArch64'
    # kcmutils_add_qml_kcm() embeds ui under :/kcm/kcm_colors and defaults
    # to plasma/kcms/systemsettings; no sibling KCMs, editor or desktop files.
    install -Dm755 "$plugin" "$out/candidate/usr/lib/qt6/plugins/plasma/kcms/systemsettings/kcm_colors.so"
    (cd "$out/candidate"; sha256sum usr/lib/qt6/plugins/plasma/kcms/systemsettings/kcm_colors.so) >"$out/FILES.sha256"
else
    echo 'Prepared source only; no ARM64 candidate or DSI proof.'
fi
