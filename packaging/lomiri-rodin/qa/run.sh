#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
src=$(realpath "${1:?pinned Lomiri source}")
panel=$(realpath "${2:?canonical panel-profile.json}")
qa=$(cd -- "$(dirname -- "$0")" && pwd)
test "$(git -C "$src" rev-parse HEAD)" = 4722c1fa5f79ef882cfdbfb1c8ab85324de4d0bf
b=$(mktemp -d)
trap 'rm -rf -- "$b"' EXIT
m="$src/plugins/Utils"
moc=${MOC:-"$(pkg-config --variable=host_bins Qt5Core)/moc"}
"$moc" "$m/displaycutoutsmodel.h" -o "$b/moc-cutouts.cpp"
"$moc" "$m/deviceconfig.h" -o "$b/moc-config.cpp"
"${CXX:-c++}" -std=c++17 -fPIC -Werror -I"$m" $(pkg-config --cflags Qt5Core deviceinfo) \
    "$m/displaycutoutsmodel.cpp" "$m/deviceconfig.cpp" "$qa/model-probe.cpp" \
    "$b/moc-cutouts.cpp" "$b/moc-config.cpp" $(pkg-config --libs Qt5Core deviceinfo) -o "$b/profile-probe"
python3 "$qa/test-profile.py" "$b/profile-probe" "$panel" -v
