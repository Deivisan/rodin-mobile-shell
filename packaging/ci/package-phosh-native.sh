#!/usr/bin/env bash
# Called after successful pinned Phoc / Stevia / Phosh builds in disposable CI.
set -euo pipefail
[[ $# == 3 ]] || { echo "usage: $0 WORK NATIVE_STAGE DIST" >&2; exit 2; }
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
WORK="$(realpath "$1")"
STAGE="$(realpath "$2")"
DIST="$(realpath "$3")"
[[ $(uname -m) == aarch64 && $STAGE == "$WORK/"* && $WORK != / && $DIST != / ]]
source_commit="$(git -c safe.directory="$ROOT" -C "$ROOT" rev-parse HEAD)"
[[ $source_commit =~ ^[0-9a-f]{40}$ && $source_commit == "${GITHUB_SHA:-$source_commit}" ]]
profile="$ROOT/profiles/phosh-rodin"
native="$WORK/alpm-native"
config="$WORK/alpm-profile"
validation="$WORK/alpm-validation"
mkdir -p "$native" "$config" "$validation" "$WORK/pam-source"

# PAM is intentionally NOT supplied by upstream Meson. Preserve exact real
# distro policy, not pam_permit or a host-generated policy. -Sw downloads only.
pam_pkg="$WORK/pam-source/phosh-0.59.0-1-aarch64.pkg.tar.xz"
pacman -Swdd --noconfirm --cachedir "$WORK/pam-source" 'phosh=0.59.0-1'
printf '%s  %s\n' 103be52b6963bd6ec02138915347ecd8a508b7f5cd29a30772475c761814e4f1 "$pam_pkg" | sha256sum -c
mkdir -p "$STAGE/etc/pam.d"
bsdtar -xOf "$pam_pkg" etc/pam.d/phosh > "$STAGE/etc/pam.d/phosh"
chmod 644 "$STAGE/etc/pam.d/phosh"

# Preserve upstream licenses alongside the actual compiled payload, including
# embedded wlroots and Meson subprojects, not license-less binary overlays.
lic="$STAGE/usr/share/licenses/phosh-rodin-native"
for component in phoc phosh stevia; do
  source_tree="$WORK/$component"
  mkdir -p "$lic/$component"
  for f in "$source_tree"/COPYING* "$source_tree"/LICENSE*; do
    [[ -e "$f" ]] || continue
    cp -a "$f" "$lic/$component/"
  done
  for subproject in "$source_tree"/subprojects/*/; do
    [[ -d "$subproject" ]] || continue
    for f in "$subproject"/COPYING* "$subproject"/LICENSE*; do
      [[ -e "$f" ]] || continue
      d="$lic/$component/subprojects/$(basename "$subproject")"
      mkdir -p "$d"
      cp -a "$f" "$d/"
    done
  done
done
# Upstream DESTDIR should not contain caches; if it does, rebuild via ALPM hooks
# rather than owning global caches that belong to all profiles.
find "$STAGE/usr/share" -type f \( -name gschemas.compiled -o -name icon-theme.cache \) -print0 |
  while IFS= read -r -d '' f; do rm -- "$f"; done
# Verify before makepkg or publishing anything. Includes all plugins/ELFs.
python3 "$ROOT/packaging/ci/check-phosh-native.py" "$STAGE" --stage |
  tee "$DIST/NATIVE-ABI.txt"

cp "$ROOT/pkgbuilds/phosh-rodin-native/PKGBUILD" "$native/"
tar --zstd -C "$STAGE" -cf "$native/native-stage.tar.zst" usr etc
sha256sum "$native/native-stage.tar.zst" | cut -d' ' -f1 > "$native/native-stage.sha256"
cp -a "$profile"/. "$config/"
# makepkg must run as a nonroot user. Do not install packages on build container
# to resolve dependencies: the named providers belong to the target, not CI.
id phosh-builder >/dev/null 2>&1 || useradd -m phosh-builder
chown -R phosh-builder:phosh-builder "$native" "$config"
for tree in "$native" "$config"; do
  cp /etc/makepkg.conf "$tree/ci-makepkg.conf"
  printf "\nPKGEXT='.pkg.tar.zst'\n" >> "$tree/ci-makepkg.conf"
  su phosh-builder -s /bin/bash -c 'cd "$1"; makepkg --config ci-makepkg.conf --nodeps --noconfirm --clean --cleanbuild' _ "$tree"
done
nativepkg="$native/phosh-rodin-native-0.59.0-1-aarch64.pkg.tar.zst"
profilepkg="$config/phosh-rodin-profile-0.1.0-2-aarch64.pkg.tar.zst"
[[ -s $nativepkg && -s $profilepkg ]]
# Inspect the actual archives; stage is only an input, not proof of package.
python3 "$ROOT/packaging/ci/test-phosh-native.py" 2>&1 | tee "$DIST/PACKAGE-GATES.txt"
python3 "$ROOT/packaging/ci/check-phosh-native.py" "$nativepkg" "$profilepkg" --archives |
  tee "$DIST/PKGINFO-PHOSH.txt"
bsdtar -xf "$nativepkg" -C "$validation"
bsdtar -xf "$profilepkg" -C "$validation"
# Only QA staging receives the common producer; it is NOT part of either ALPM
# archive or published as a duplicate of the internal contract package.
python3 "$profile/stage-contract.py" "$validation"
# Generate a temporary-container locale allowing the real locale test to run.
localedef -i pt_BR -f UTF-8 pt_BR.UTF-8
python3 "$profile/tests/profile.py" "$validation" 2>&1 | tee "$DIST/PROFILE-GATES.txt"
# Run additional real ABI and source tests against validated extracted files.
python3 "$ROOT/packaging/ci/check-phosh-native.py" "$validation" --stage |
  tee "$DIST/INSTALLED-ABI.txt"
cp "$nativepkg" "$profilepkg" "$DIST/"
(cd "$DIST"; sha256sum phosh-rodin-*.pkg.tar.zst > SHA256SUMS)
# Source and build provenance, not device/runtime proof.
printf 'source_commit=%s\n' "$source_commit" >> "$DIST/BUILDINFO"
printf 'arch=%s glibc=%s gcc=%s\n' "$(uname -m)" "$(pacman -Q glibc)" "$(pacman -Q gcc)" >> "$DIST/BUILDINFO"
pacman -Q > "$DIST/PACKAGES.txt"
sha256sum /var/lib/pacman/sync/*.db > "$DIST/ALARM-INDEX-SHA256SUMS"
printf 'artifact_type=patched-arm64-alpm; native_and_profile_separate=yes; common_package_separate=yes; physical_test=NOT_RUN; host_solver=NOT_RUN\n' >> "$DIST/BUILDINFO"
