#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
src=$(realpath "${1:?patched Glacier source}")
contract=$(realpath "${2:?4d75332 hardware/rodin directory}")
qa=$(cd -- "$(dirname -- "$0")" && pwd)
b=$(mktemp -d)
trap 'rm -rf -- "$b"' EXIT
m="$src/src/models"
moc=${MOC:-"$(pkg-config --variable=libexecdir Qt6Core)/moc"}
"$moc" "$m/rodinhoststatus.h" -o "$b/moc.cpp"
"${CXX:-c++}" -std=c++17 -Werror -fPIC -I"$m" $(pkg-config --cflags Qt6Core) \
    "$m/rodinhoststatus.cpp" "$b/moc.cpp" "$qa/probe.cpp" $(pkg-config --libs Qt6Core) -o "$b/probe"
python3 "$qa/test-producer.py" "$b/probe" "$contract" -v
