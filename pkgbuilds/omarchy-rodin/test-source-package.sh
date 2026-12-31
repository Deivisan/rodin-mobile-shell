#!/usr/bin/env bash
# Host packaging test; not an installer. No sudo, pacman transactions, or device.
set -euo pipefail
[[ $# == 2 && -f $2 ]] || { echo 'usage: test-source-package.sh CHECKOUT MAKEPKG_CONF' >&2; exit 2; }
checkout=$(git -C "$1" rev-parse --show-toplevel)
conf=$(realpath -- "$2"); here=$(cd -- "$(dirname -- "$0")" && pwd)
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
mkdir -p "$t"/{home,build,recipe,out,srcout,cache}
export HOME="$t/home" SOURCE_DATE_EPOCH=1798704000
{ cat "$conf"; printf '\n'; printf 'BUILDDIR=%q\nPKGDEST=%q\nSRCPKGDEST=%q\nSRCDEST=%q\n' "$t/build" "$t/out" "$t/srcout" "$t/cache"; } >"$t/conf"
cp "$here/PKGBUILD" "$t/recipe/"
"$here/prepare-source.sh" "$checkout" "$t/cache"
cd "$t/recipe"; makepkg --config "$t/conf" --printsrcinfo >.SRCINFO
makepkg --config "$t/conf" --source --nodeps --noconfirm
makepkg --config "$t/conf" -C --nodeps --noconfirm
mv "$t/out" "$t/out.first"; mv "$t/cache" "$t/cache.first"; mv "$t/build" "$t/build.first"; cd "$t"; mv recipe recipe.first
mkdir -p recipe build out cache
srcpkgs=("$t"/srcout/*.src.tar*); [[ ${#srcpkgs[@]} == 1 && -f ${srcpkgs[0]} ]]
bsdtar -xf "${srcpkgs[0]}" -C recipe --strip-components 1
cd recipe
makepkg --config "$t/conf" -C --nodeps --noconfirm
p=( "$t"/out/*.pkg.tar* ); [[ ${#p[@]} == 1 && -f ${p[0]} ]]
cmp "${p[0]}" "$t/out.first/${p[0]##*/}"
sha256sum "${p[0]}"
# Fresh source cache; makepkg must reject the revision even when a prior build exists.
mv "$t/cache" "$t/cache.replay"; mkdir "$t/cache"
inputs=( omarchy-rodin-*.tar ); [[ ${#inputs[@]} == 1 && -f ${inputs[0]} ]]; printf 'x' >>"${inputs[0]}"
if LC_ALL=C makepkg --config "$t/conf" --force --verifysource --nodeps > "$t/check.log" 2>&1; then echo 'accepted modified distfile' >&2; exit 1; fi
grep -Eq 'FAILED|integrity check' "$t/check.log"
echo 'PASS: only srcpkg replayed, package bytes equal, modified source rejected'
