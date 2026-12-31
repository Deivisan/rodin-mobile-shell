#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Integrate verified archive artifacts; no recompilation or target execution.
set -euo pipefail
archive=$(realpath "${1:?provider artifact cache}")
base=$(realpath "${2:?verified Qt5 ALARM sysroot WITHOUT private prefix}")
processcache=$(realpath "${3:?process provider ALARM archives}")
work=$(realpath "${4:?empty private workdir}")
p=$(cd -- "$(dirname -- "$0")" && pwd)
[[ -d $work && -z "$(ls -A "$work")" && $work != / && ! -e $base/opt/lomiri-rodin ]]
sys="$work/sysroot"; staged="$work/staged"
mkdir "$sys" "$staged" "$work/cmake-extras"
cp -a --reflink=auto "$base/." "$sys/"
python3 "$p/../process-providers/prepare-inputs.py" "$processcache" "$sys" "$work/cmake-extras"
python3 "$p/assemble.py" "$archive" "$staged" > "$work/owners.json"
python3 "$p/../check.py" stage "$staged"
cp -a "$staged/opt" "$sys/"
export PKG_CONFIG_SYSROOT_DIR="$sys" PKG_CONFIG_LIBDIR="$sys/opt/lomiri-rodin/lib/pkgconfig:$sys/usr/lib/pkgconfig:$sys/usr/share/pkgconfig" PKG_CONFIG_PATH=
for module in deviceinfo properties-cpp process-cpp gsettings-qt liblomiri-api lomiri-shell-application Qt5Sensors; do
    printf '%s=%s\n' "$module" "$(pkg-config --modversion "$module")"
done | tee "$work/versions.txt"
pkg-config --exists 'lomiri-shell-application = 28' 'Qt5Sensors = 5.15.19'
python3 "$p/../cross-deviceinfo/elf-audit.py" "$staged" "$sys" \
    --file bin/device-info --file lib/libdeviceinfo.so.0.2.0 \
    --file lib/libprocess-cpp.so.3.0.0 --file qa/process-probe-arm64 \
    --file lib/libgsettings-qt.so.1.0.0 --file lib/qt5/qml/GSettings/libGSettingsQmlPlugin.so \
    --file qa/gsettings-probe-arm64 --file lib/liblomiri-api.so.0.2 --file qa/api28-probe-arm64 \
    --file lib/libQt5Sensors.so.5.15.19 --file qa/qtsensors-probe-arm64 \
    --pinned-sysroot-runpaths "$p/../qt5-providers/pinned-runpaths.json" > "$work/elf-evidence.json"
for module in mirserver miroil miral mirwayland lomiri-app-launch-0 lomiri-url-dispatcher click-0.4; do
    if pkg-config --exists "$module"; then printf '%s PRESENT (not runtime)\n' "$module"
    else printf '%s MISSING\n' "$module"; fi
done | tee "$work/missing.txt"
printf 'PROVIDER_STAGE_ELF_PASS_ONLY; QTMIR_NOT_BUILT; RUNTIME_NOT_TESTED\n'
