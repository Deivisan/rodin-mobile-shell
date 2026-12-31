#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# No package manager transaction, install, network, daemon or sudo.
set -euo pipefail
[[ $# == 1 && ! -e $1 ]] || { echo "usage: $0 NEW_BUILD_DIRECTORY" >&2; exit 2; }
src="$(cd -- "$(dirname -- "$0")" && pwd -P)"
mkdir -m 700 -- "$1"
out=$(cd -- "$1" && pwd -P)
mkdir -p "$out"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS}
cp -- "$src"/{99-sailfish-rodin.ini,panel-profile.json,SilicaMetrics.qml,LICENSE} "$out/SOURCES/"
cp "$src/rpm/sailfish-rodin.spec" "$out/SPECS/"
export SOURCE_DATE_EPOCH=1735689600 TZ=UTC LC_ALL=C
rpmbuild -bb --define "_topdir $out" --define "_buildhost rodin-builder.invalid" \
  --define '_rpmformat 4' --define '_binary_payload w9.gzdio' \
  --define 'use_source_date_epoch_as_buildtime 1' --define 'clamp_mtime_to_source_date_epoch 1' \
  --define 'build_mtime_policy clamp_to_source_date_epoch' "$out/SPECS/sailfish-rodin.spec"
