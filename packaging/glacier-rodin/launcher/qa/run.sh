#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Compile just the real native homescreen model, not a compositor or a kernel.
set -euo pipefail
src=$(realpath "${1:?usage: run.sh PATCHED_GLACIER_SOURCE}")
qa=$(cd -- "$(dirname -- "$0")" && pwd)
b=$(mktemp -d)
trap 'rm -rf -- "$b"' EXIT
m="$src/src/models"
moc=${MOC:-"$(pkg-config --variable=libexecdir Qt6Core)/moc"}
"$moc" "$m/homescreenappmodel.h" -o "$b/moc.cpp"
# shellcheck disable=SC2046
"${CC:-cc}" -Werror -fPIC $(pkg-config --cflags gio-unix-2.0) -c "$m/rodindesktopentry.c" -o "$b/entry.o"
# shellcheck disable=SC2046
"${CXX:-c++}" -std=c++17 -Werror -fPIC -I"$m" $(pkg-config --cflags Qt6Core) \
    "$m/homescreenappmodel.cpp" "$b/moc.cpp" "$qa/model-probe.cpp" "$b/entry.o" \
    $(pkg-config --libs Qt6Core gio-unix-2.0) -o "$b/model-probe"
python3 "$qa/test-seed.py" "$b/model-probe" -v
