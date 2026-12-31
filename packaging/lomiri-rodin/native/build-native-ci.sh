#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Build Arch binaries, never install .deb or change the Rodin host.
set -euo pipefail
[[ $(uname -m) == aarch64 && -n ${GITHUB_ACTIONS:-} && ${RODIN_NATIVE_LOMIRI_CI:-} == 1 && ! -d /proc/device-tree ]] || { echo "DISPOSABLE_ALARM_ARM64_ONLY"; exit 2; }
. /etc/os-release
[[ $ID == archarm || $ID == arch ]] || exit 2
p=$(cd -- "$(dirname -- "$0")" && pwd)
mode=${1:-mir}
[[ $mode == mir || $mode == qtmir ]] || exit 2
prefix=/opt/lomiri-rodin
test ! -e "$prefix" || { echo "fresh private prefix required"; exit 2; }
tmp=$(mktemp -d)
out="$PWD/dist/lomiri-rodin-native"; mkdir -p "$out"
pacman -Q > "$out/build-abi.txt"
# Build VM provisioned from one signed ALARM repository snapshot. No pacman -Sy
# here; if repository has moved, stop rather than updating the actual device.
python3 "$p/check.py" seed "$mode" "$out/build-abi.txt"
python3 "$p/prepare-sources.py" "$tmp" deviceinfo mir
export PKG_CONFIG_PATH="$prefix/lib/pkgconfig:$prefix/share/pkgconfig"
export CMAKE_PREFIX_PATH="$prefix"
export LD_LIBRARY_PATH="$prefix/lib"
function build() {
    local n=$1; shift
    local dest="$tmp/install-$n"
    cmake -S "$tmp/source/$n" -B "$tmp/build-$n" -G Ninja \
      "-DCMAKE_INSTALL_PREFIX=$prefix" "-DCMAKE_INSTALL_LIBDIR=lib" \
      "-DCMAKE_INSTALL_SYSCONFDIR=$prefix/etc" "-DCMAKE_INSTALL_LOCALSTATEDIR=$prefix/var" \
      "-DCMAKE_INSTALL_RUNSTATEDIR=$prefix/run" -DCMAKE_BUILD_TYPE=Release "$@"
    cmake --build "$tmp/build-$n" --parallel "${RODIN_BUILD_JOBS:-2}"
    DESTDIR="$dest" cmake --install "$tmp/build-$n"
    python3 "$p/check.py" stage "$dest"
    # Only the already-audited private payload enters this disposable container.
    mkdir -p "$prefix"
    cp -a "$dest$prefix/." "$prefix/"
}
build deviceinfo -DDISABLE_TESTS=ON -DWITH_EXTRAS=OFF
build mir -DMIR_PLATFORM=wayland -DMIR_ENABLE_TESTS=OFF -DMIR_ENABLE_RUST=OFF -DMIR_USE_APPARMOR=OFF
test -x "$prefix/bin/miral-shell"
find "$prefix/lib" -name '*wayland*.so*' | grep -q .
if [[ $mode == qtmir ]]; then
    # Exact Debian QtMir snapshot contains Mir2.28 patches. No dummy .pc or
    # Qt6 substitute. The deps below are NOT currently packaged in ALARM.
    # Future prebuilt deps are accepted only as a staged private tree. This
    # doesn't claim that such a complete dependency artifact exists today.
    if [[ -n ${RODIN_QTMIR_PREREQS_DESTDIR:-} ]]; then
        deps=$(realpath "$RODIN_QTMIR_PREREQS_DESTDIR")
        python3 "$p/check.py" stage "$deps"
        # Refuse replacing anything from this Mir/deviceinfo build.
        while IFS= read -r -d '' f; do
            rel=${f#"$deps$prefix/"}
            [[ ! -e "$prefix/$rel" && ! -L "$prefix/$rel" ]] || { echo "prereq collision: $rel"; exit 3; }
        done < <(find "$deps$prefix" \( -type f -o -type l \) -print0)
        cp -a "$deps$prefix/." "$prefix/"
    fi
    required=(deviceinfo mirserver miral miroil mirwayland process-cpp lomiri-app-launch-0 lomiri-url-dispatcher gsettings-qt lomiri-shell-application)
    missing=()
    for mod in "${required[@]}"; do pkg-config --exists "$mod" || missing+=("$mod"); done
    if ! pkg-config --exists Qt5Sensors; then missing+=(Qt5Sensors); fi
    if ! pkg-config --exists 'lomiri-shell-application = 28'; then missing+=(lomiri-shell-application-api-28); fi
    if (( ${#missing[@]} )); then
      printf 'QTMIR_DEPENDENCY_BLOCKED %s\n' "${missing[@]}" >&2
      exit 3
    fi
    python3 "$p/prepare-sources.py" "$tmp" qtmir
    build qtmir -DWITH_MIR2=ON -DNO_TESTS=ON -DWITH_VALGRIND=OFF -DWITH_CONTENTHUB=OFF
    test -f "$prefix/lib/qt5/plugins/platforms/libqpa-mirserver.so"
fi
# Stage artifact, not a transaction on Arch. A changed target ABI blocks deployment.
tar -C / -cf "$out/$mode-private.tar" opt/lomiri-rodin
sha256sum "$out/$mode-private.tar" > "$out/SHA256SUMS"
