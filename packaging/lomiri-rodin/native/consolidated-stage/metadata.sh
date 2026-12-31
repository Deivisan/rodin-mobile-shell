#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Check every module's exact installed metadata, including failures in shell substitutions.
set -euo pipefail
for pin in deviceinfo=0.2.0 properties-cpp=0.0.3 process-cpp=3.0.0 \
           gsettings-qt=1.1.1 liblomiri-api=0.2.0 lomiri-shell-application=28 Qt5Sensors=5.15.19; do
    module=${pin%=*}
    expected=${pin#*=}
    pkg-config --exists "$module = $expected"
    version=$(pkg-config --modversion "$module")
    [[ $version == "$expected" ]] || exit 2
    printf '%s=%s\n' "$module" "$version"
done
