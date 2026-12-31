#!/usr/bin/env bash
# Build the one local, deterministic distfile from a verified full Git commit.
# The user's working tree is not an input. Third-party runtimes are not bundled.
set -euo pipefail
[[ $# == 2 && -d $2 ]] || { echo 'usage: prepare-source.sh RODIN_CHECKOUT DISTDIR' >&2; exit 2; }
pin=eef047526d18df644509294cb4da592cb7b25af6
root=$(git -C "$1" rev-parse --show-toplevel)
dest=$(realpath -e -- "$2")
here=$(cd -- "$(dirname -- "$0")" && pwd)
test "$(git -C "$root" rev-parse --verify "$pin^{commit}")" = "$pin"
name="omarchy-rodin-$pin.tar"
src=packaging/omarchy-rodin
files=(":(glob)$src/*.patch")
for f in prepare.py seed-home.py check-qml.py sources.json panel-profile.json daily.json rodin.lua LICENSE-upstream.md LICENSE-upstream-MIT.txt; do files+=("$src/$f"); done
if [[ -e "$dest/$name" || -L "$dest/$name" ]]; then
    [[ -f "$dest/$name" && ! -L "$dest/$name" ]] || exit 1
    (cd "$dest" && sha256sum --check --strict "$here/SOURCE.sha256"); exit
fi
tmp=$(mktemp -d "$dest/.omarchy-source.XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
git -C "$root" -c tar.umask=0022 archive --format=tar --prefix=profile/ --output="$tmp/$name" "$pin" -- "${files[@]}"
(cd "$tmp" && sha256sum --check --strict "$here/SOURCE.sha256")
# No replacing a concurrently written or unrelated destination.
ln -- "$tmp/$name" "$dest/$name"
