#!/usr/bin/env bash
# CI-only ARM64 Quickshell with the private Qt ABI of the existing Rodin lab.
# Deliberately does not build or install Hyprland/Aquamarine or touch a device.
set -Eeuo pipefail
trap 'rc=$?; printf "CI failure rc=%s line=%s command=%s\\n" "$rc" "$LINENO" "$BASH_COMMAND" >&2; exit "$rc"' ERR
[[ ${GITHUB_ACTIONS:-} == true && ${GITHUB_EVENT_NAME:-} == workflow_dispatch &&
   ${GITHUB_REF_NAME:-} == deivsub/omarchy-quickshell-ci-20261231 &&
   $(uname -m) == aarch64 && $EUID == 0 ]]
root=$(pwd -P)
pin=4f508be500dea6e5732cc3d50382a0048b17e7b1
donor=3887f8cd7439cd27974d2e0999fe1da9c1183869
qt=6.12.1
prefix=/opt/quickshell-rodin-0.3.2-qt6.12.1
out="$root/dist/quickshell-rodin"
[[ ! -e "$out" ]]
mkdir -p "$out"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cache="$work/cache"
mkdir "$cache"

# Existing laboratory versions, from R30 runtime-package-plan + ALARM extra.db.
# Require the exact archived package bytes, not only installed version strings.
cat > "$out/qt-archive-sha256.txt" <<'QT'
2f1cb70ea63665e77c5f9afeb18c231a3caec8cbe01594c8ed0b81c1242d8853  qt6-base-6.12.1-2-aarch64.pkg.tar.xz
740e347fdb21efa2522a33453aea196df5f870d9c9ee49cf4910a0681991b042  qt6-declarative-6.12.1-1-aarch64.pkg.tar.xz
c147e61bf68a9ab04c12e71d1609e6d38daa142c6ebb5bfcf8c8f12a3b8e2f82  qt6-wayland-6.12.1-1-aarch64.pkg.tar.xz
6f0c16247accc9bc08328fd322a65cf55879222edeb9ca3c3c437f22b5d5e02f  qt6-shadertools-6.12.1-1-aarch64.pkg.tar.xz
09321636b02ffbd50a9bd710fbf2cfe1e957832b6c1bc74f8444435bb8070127  qt6-svg-6.12.1-1-aarch64.pkg.tar.xz
QT
qtpkg=(qt6-base qt6-declarative qt6-wayland qt6-shadertools qt6-svg)
grep -q '^DisableSandbox' /etc/pacman.conf || sed -i '/^\[options\]/a DisableSandbox' /etc/pacman.conf
sed -i 's/^CheckSpace/#CheckSpace/' /etc/pacman.conf
sig=$(pacman-conf SigLevel)
grep -Eq '(^|[[:space:]])(Required|PackageRequired)([[:space:]]|$)' <<<"$sig"
while IFS= read -r repo; do
  r=$(pacman-conf --repo "$repo" SigLevel)
  r=${r:-$sig}
  grep -Eq '(^|[[:space:]])(Required|PackageRequired)([[:space:]]|$)' <<<"$r"
  ! grep -Eq '(^|[[:space:]])(Never|Optional|PackageNever|PackageOptional)([[:space:]]|$)' <<<"$r"
done < <(pacman-conf --repo-list)
pacman -Sy --noconfirm
pacman -Sw --noconfirm --cachedir "$cache" "${qtpkg[@]}"
(cd "$cache"; sha256sum -c "$out/qt-archive-sha256.txt")
# A single full upgrade in the disposable runner; never install stock Mesa on Rodin.
# Keep ALL default Quickshell backends, and use distribution cpptrace (no vendored download).
pacman -Su --noconfirm --needed --cachedir "$cache" \
  git ccache zstd cmake ninja gcc gcc-libs make python patch pkgconf \
  "${qtpkg[@]}" cpptrace jemalloc cli11 libdrm wayland wayland-protocols \
  spirv-tools vulkan-headers libxcb libpipewire pam polkit glib2 mesa libglvnd
pacman -Q "${qtpkg[@]}" | sort > "$out/qt-versions.txt"
cat > "$work/qt-expected" <<'VERSIONS'
qt6-base 6.12.1-2
qt6-declarative 6.12.1-1
qt6-shadertools 6.12.1-1
qt6-svg 6.12.1-1
qt6-wayland 6.12.1-1
VERSIONS
diff -u "$work/qt-expected" "$out/qt-versions.txt"
qtcore_version=$(pkg-config --modversion Qt6Core)
printf 'Qt6Core pkg-config: %s\n' "$qtcore_version"
[[ "$qtcore_version" == "$qt" ]]
pacman -Q | sort > "$out/build-packages.txt"
# Arch places qmlcachegen directly under /usr/lib/qt6 in this release.
# Derive the actual path from the signed package ownership (not from PATH).
mapfile -t qmlfiles < <(pacman -Qql qt6-declarative | grep -E '^/usr/lib/qt6/([^/]+/)?qmlcachegen$' | sort -u)
compiler=
for q in "${qmlfiles[@]}"; do
  if [[ -x "$q" && -f "$q" ]]; then
    if [[ -n "$compiler" && "$(readlink -f "$compiler")" != "$(readlink -f "$q")" ]]; then
      printf 'Ambiguous qmlcachegen: %s and %s\n' "$compiler" "$q" >&2; exit 3
    fi
    compiler=$q
  fi
done
[[ -n "$compiler" ]]
qml_version=$("$compiler" --version 2>&1)
printf 'QML tool: %s => %s\n' "$compiler" "$qml_version"
[[ "$qml_version" == "qmlcachegen $qt" ]]
fetch() {
  git init -q "$3"
  git -C "$3" remote add origin "$1"
  git -C "$3" fetch -q --depth=1 origin "$2"
  git -C "$3" checkout -q --detach FETCH_HEAD
  [[ $(git -C "$3" rev-parse HEAD) == "$2" ]]
}
fetch https://github.com/Cube-Oakley/omarchy-mobile.git "$donor" "$work/donor"
python3 -B "$root/packaging/omarchy-rodin/prepare.py" "$work/donor" "$work/profile"
python3 -B "$root/packaging/omarchy-rodin/check-qml.py" "$work/profile" --compiler "$compiler" > "$out/qml-receipt.json"
python3 - "$out/qml-receipt.json" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]))
assert r['pinned_sources']==len(r['qml_files'])==20 and r['compiler']=='qmlcachegen 6.12.1',r
assert r['scope']=='offline/host'
PY
echo "20/20 final pinned QML bytecode compiled (not a session)."

fetch https://github.com/quickshell-mirror/quickshell.git "$pin" "$work/src"
# Rebuild the upstream stable release on the exact Qt private headers.
cmake -S "$work/src" -B "$work/build" -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$prefix" \
  -DINSTALL_QML_PREFIX=lib/qt6/qml -DDISTRIBUTOR=Rodin-Arch-Qt6.12.1 \
  -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DCMAKE_CXX_COMPILER_LAUNCHER=ccache \
  -DVENDOR_CPPTRACE=OFF -DFETCHCONTENT_FULLY_DISCONNECTED=ON \
  -DBUILD_TESTING=OFF -DCMAKE_PREFIX_PATH=/usr
cmake --build "$work/build" --parallel 3
stage="$work/stage"
mkdir "$stage"
DESTDIR="$stage" cmake --install "$work/build"
bindir="$stage$prefix/bin"
test -x "$bindir/quickshell"
# Explicit no-session compatibility probe provided by Quickshell itself.
readelf -h "$bindir/quickshell" > "$out/elf-header.txt"
grep -Eq 'Machine:.*AArch64' "$out/elf-header.txt"
readelf -n -d --version-info "$bindir/quickshell" > "$out/elf-abi.txt"
ldd -r "$bindir/quickshell" > "$out/ldd.txt" 2>&1
! grep -Ei 'not found|undefined symbol' "$out/ldd.txt"
mkdir -m700 "$work/home" "$work/runtime"
env -i PATH=/usr/bin:/bin HOME="$work/home" XDG_RUNTIME_DIR="$work/runtime" LC_ALL=C.UTF-8 \
    timeout 10 "$bindir/quickshell" --private-check-compat
env -i PATH=/usr/bin:/bin HOME="$work/home" XDG_RUNTIME_DIR="$work/runtime" LC_ALL=C.UTF-8 \
    timeout 10 "$bindir/quickshell" --version > "$out/version.txt"
grep -Eq '0\.3\.2' "$out/version.txt"
printf 'Quickshell --private-check-compat rc=0 (build Qt/runtime Qt %s)\n' "$qt" > "$out/compatibility.txt"
# No compiled Qt/GPU libraries, no session registration in /usr, no global wrapper.
[[ ! -e "$stage/usr" && ! -e "$stage/etc" ]]
[[ $(readlink "$bindir/qs") == "$prefix/bin/quickshell" ]]
install -Dm644 "$work/src/LICENSE" "$stage$prefix/share/licenses/quickshell/LGPL-3.0.txt"
install -Dm644 "$work/src/LICENSE-GPL" "$stage$prefix/share/licenses/quickshell/GPL-3.0.txt"
(cd "$stage"; find opt -type f -print0 | sort -z | xargs -0 sha256sum > "$out/payload-sha256.txt")
tar --sort=name --owner=0 --group=0 -I 'zstd -3 -T1' -C "$stage" -cf "$out/quickshell-rodin-aarch64.tar.zst" opt
git -C "$work/src" archive --format=tar --prefix=quickshell-0.3.2/ "$pin" | zstd -q -3 -T1 > "$out/quickshell-corresponding-source.tar.zst"
cp "$root/packaging/omarchy-native/build-quickshell-ci.sh" "$out/build-quickshell-ci.sh"
printf 'quickshell=%s\nprofile_donor=%s\nrecipe_commit=%s\nqt=%s\n' "$pin" "$donor" "$GITHUB_SHA" "$qt" > "$out/sources.txt"
printf 'scope=private candidate; not installed; not a DSI or Mali receipt\n' >> "$out/sources.txt"
(cd "$out"; sha256sum ./*.tar.zst qml-receipt.json build-packages.txt sources.txt compatibility.txt qt-archive-sha256.txt qt-versions.txt build-quickshell-ci.sh > SHA256SUMS)
echo "Candidate ARM64; exact Qt compatibility PASS in runner only. No target session."
