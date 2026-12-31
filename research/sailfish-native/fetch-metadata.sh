#!/usr/bin/env bash
set -euo pipefail
# Only catalog metadata; does not fetch RPMs, accept a license, or run an installer.
[[ $# == 1 ]] || { echo "usage: $0 NEW_EMPTY_DIRECTORY" >&2; exit 2; }
mkdir -- "$1"
cd -- "$1"
core=https://releases.jolla.com/releases/5.2.0.22/jolla/aarch64
native=https://repo.sailfishos.org/obs/nemo:/devel:/hw:/native-common/sailfish_latest_aarch64
fetch() { curl --proto '=https' --proto-redir '=https' -fLsS --max-time 30 "$1" -o "$2"; }
fetch "$core/repodata/repomd.xml" core.xml
fetch "$core/repodata/repomd.xml.asc" core.xml.asc
fetch "$core/repodata/repomd.xml.key" core.xml.key
fetch "$core/repodata/1e21dcf68cd4b98fe2555ecc5509b957a1446ba3a1565c8edf01ebbcd0f37ee4-primary.xml.gz" core-primary.gz
fetch "$native/repodata/repomd.xml" native.xml
fetch "$native/repodata/4a428145d99fc9656575f20bbb598b523f232c9a1fbba8c1a189bbe439883e71-primary.xml.gz" native-primary.gz
