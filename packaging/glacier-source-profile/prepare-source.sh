#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Offline source preparation only. Does not build, install, launch, or touch hardware.
set -euo pipefail
bundle=$(cd -- "$(dirname -- "$0")" && pwd)
work=$(realpath "${1:?empty destination for patched sources}")
[[ -d $work && -z "$(ls -A "$work")" && $work != / && $work != "$bundle" ]] || exit 2
(cd "$bundle";sha256sum -c SOURCE-SHA256SUMS)
# Immutable, exact upstream source archive hashes checked above.
tar --no-same-owner --no-same-permissions -xzf "$bundle/upstream/glacier-home-2.1.tar.gz" -C "$work"
tar --no-same-owner --no-same-permissions -xzf "$bundle/upstream/lipstick-1.8.0.tar.gz" -C "$work"
cd "$work/glacier-home-2.1"
for name in 01-host-status 02-panel 03-cards 04-launcher 05-ui-profile 06-safe-close; do
    git apply --check "$bundle/patches/$name.patch"
    git apply "$bundle/patches/$name.patch"
done
printf '%s\n' 'SOURCE_PATCHSTACK_PREPARED_ONLY: Glacier 2.1 + Lipstick 1.8.0 source; runtime NOT_BUILT.'
