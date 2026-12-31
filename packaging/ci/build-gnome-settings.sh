#!/usr/bin/env bash
# Dedicated ARM64 Settings build inside the existing disposable Actions container.
# It consumes the pinned #111 PKGBUILD. Never install the result on a real host.
set -Eeuo pipefail
trap 'rc=$?; echo "Settings build/verification failed at line $LINENO (rc=$rc)" >&2; exit "$rc"' ERR
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
DIST="$ROOT/dist"
[[ $(uname -m) == aarch64 && ${CI:-} == true && ${GITHUB_ACTIONS:-} == true && $EUID == 0 ]]
[[ ${GNOME_RODIN:-} == 1 && ${MODE:-} == pinned && ${CUSTOM_REF:-} == settings-51.2.1 ]]
recipe="$(git -c safe.directory="$ROOT" -C "$ROOT" rev-parse HEAD)"
[[ $recipe =~ ^[0-9a-f]{40}$ && $recipe == "${GITHUB_SHA:?}" ]]
[[ ! -e "$DIST" ]]
mkdir -p "$DIST"
work="$(mktemp -d /var/tmp/gnome-rodin-settings.XXXXXX)"
trap 'rm -rf -- "$work"' EXIT
cp "$ROOT/configs/gnome-rodin/settings/"{PKGBUILD,about.patch,probe-about.py} "$work/"
cd "$work"
# Obtain declared build/check and runtime build dependencies, with the one
# explicit container-only substitution. Stock Shell is not a packaged file or
# an accepted dependency of the resulting ALPM. No mock package is installed.
source ./PKGBUILD
[[ $pkgname == gnome-control-center-rodin && $pkgver == 51.2.1 && $pkgrel == 1 ]]
actual=()
for dep in "${depends[@]}" "${makedepends[@]}" "${checkdepends[@]}"; do
    if [[ $dep == gnome-rodin-runtime=51.2.mobile.27.r129-1 ]]; then
        actual+=(gnome-shell)
    else
        actual+=("$dep")
    fi
done
pacman -S --noconfirm --needed "${actual[@]}" python zstd
pacman -T "${actual[@]}"
pacman -Q > "$DIST/PACKAGES.txt"
# Use makepkg unprivileged. Source checksum validation and --fuzz=0 preparation
# must pass; no network dependencies beyond the declared pinned source tarball.
useradd -m gnome-rodin-builder
chown -R gnome-rodin-builder:gnome-rodin-builder "$work"
runuser -u gnome-rodin-builder -- bash -exc '
    export MAKEFLAGS="-j$(nproc)"
    makepkg --noconfirm --nodeps --verifysource
    makepkg --noconfirm --nodeps --nobuild
    python3 probe-about.py src/gnome-control-center-51.2.1
    makepkg --noconfirm --nodeps --noextract --log
' | tee "$DIST/BUILD-TESTS.txt"
# makepkg has run the normal recipe check() (with Xvfb) and packaged it.
# The ALARM image controls PKGEXT; do not assume zstd (ALARM uses xz too).
shopt -s nullglob
packages=()
for candidate in gnome-control-center-rodin-51.2.1-1-aarch64.pkg.tar.*; do
    case $candidate in *.xz|*.zst|*.gz) packages+=("$candidate");; esac
done
if (( ${#packages[@]} != 1 )); then
    printf 'Expected one makepkg archive, found %s\n' "${#packages[@]}" >&2
    find . -maxdepth 1 -type f -printf '%f %s\n' >&2
    exit 2
fi
package="${packages[0]}"
[[ -s "$package" ]]
printf 'makepkg archive: %s\n' "$package"
# Preserve the raw package and tests before any post-build gate. In the event
# of a failed gate the workflow publishes these separately as UNVERIFIED,
# not as the normal successful artifact. They can be audited without rerun.
cp "$package" "$DIST/"
cp "$work"/src/build/meson-logs/testlog.txt "$DIST/MESON-TESTLOG.txt"
printf 'recipe=%s\npackage_sha256=%s\nstatus=UNVERIFIED_UNTIL_ALL_GATES_PASS\n' \
    "$recipe" "$(sha256sum "$package" | cut -d' ' -f1)" > "$DIST/RAW-RECEIPT.txt"
bsdtar -xOf "$package" .PKGINFO > "$DIST/PKGINFO"
for required in 'pkgname = gnome-control-center-rodin' 'pkgver = 51.2.1-1' 'arch = aarch64' 'provides = gnome-control-center=51.2.1' 'conflict = gnome-control-center' 'depend = gnome-rodin-runtime=51.2.mobile.27.r129-1'; do
    if ! grep -Fxq "$required" "$DIST/PKGINFO"; then
        printf 'Wrong metadata; missing: %s\n' "$required" >&2; cat "$DIST/PKGINFO" >&2; exit 2
    fi
done
if grep -Eq '^depend = (mesa|mesa-amber|libglvnd|llvm-libs|gnome-shell|mutter)([<>=]|$)|^replaces = ' "$DIST/PKGINFO"; then
    echo 'Forbidden stock fallback or replace' >&2; exit 2
fi
bsdtar -tf "$package" > "$DIST/PAYLOAD.txt"
if grep -E '^usr/share/(gettext/its/gnome-keybindings\.|pkgconfig/gnome-keybindings\.pc|gnome-control-center/keybindings/)' "$DIST/PAYLOAD.txt"; then
    echo 'gnome-keybindings ownership collision' >&2; exit 2
fi
# Inspect all ELF (not only executable files) and retain imports/architecture;
# an actual linked ARM64 output is required, not a package with source only.
mkdir -p inspect
bsdtar -xf "$package" -C inspect
[[ -s inspect/usr/bin/gnome-control-center ]]
count=0
: > "$DIST/ELF.txt"
: > "$DIST/NEEDED.txt"
while IFS= read -r -d '' file; do
    [[ $(od -An -N4 -tx1 "$file" | tr -d " \n") == 7f454c46 ]] || continue
    header="$(LC_ALL=C readelf -h "$file")"
    grep -Eq 'Class: +ELF64' <<<"$header"
    grep -Eq 'Machine: +AArch64' <<<"$header"
    printf '%s\n' "${file#inspect/}" >> "$DIST/ELF.txt"
    LC_ALL=C readelf -d "$file" | sed -n 's/.*(NEEDED).*\[\(.*\)\]/\1/p' >> "$DIST/NEEDED.txt"
    count=$((count+1))
done < <(find inspect -type f -print0)
(( count > 0 ))
sort -u -o "$DIST/NEEDED.txt" "$DIST/NEEDED.txt"
sort -o "$DIST/ELF.txt" "$DIST/ELF.txt"
{
    echo "recipe=$recipe"
    echo 'component=gnome-control-center-rodin 51.2.1-1'
    echo 'source=6dab67eab50ec842ae55c797b180b853b8a8d3f0292cf4325a081fbb5b75ffc1'
    echo 'patch=ef08d665a79d07fb7079fd74916aa5d8f6212b03e23d705dc0d11aed7b54509a'
    echo 'runtime=gnome-rodin-runtime=51.2.mobile.27.r129-1'
    echo 'build-only stock shell/dependencies in disposable CI; package excludes them'
    echo "elf64_aarch64=$count"
    echo 'source_probe=PASS'
    echo 'meson_check=PASS'
    echo 'physical=NOT_TESTED'
    (cd "$DIST"; sha256sum "$package")
} > "$DIST/BUILDINFO"
rm -- "$DIST/RAW-RECEIPT.txt"
ls -lh "$DIST"
