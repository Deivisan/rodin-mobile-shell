#!/usr/bin/env bash
# One public, manual AArch64 CI job, bounded pinned targets (five or two linker-only retry). No rootfs/EROFS,
# driver, device, runtime-provider publish or install. Existing KWin/QRC reused.
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true && $(uname -m) == aarch64 ]] || {
    echo 'This recipe builds only on the native public ARM64 CI runner.' >&2; exit 64;
}
PRIMARY=kde-rodin-components
. "$(dirname "$0")/lib.sh"
[[ "$MODE" == pinned ]]
case "$CUSTOM_REF" in
    kde-rodin-components)
        labels=(settings navigation folio colors about)
        linker_retry=0
        ;;
    kde-rodin-components-linker)
        labels=(settings colors)
        linker_retry=1
        ;;
    *) exit 64 ;;
esac
jobs=${RODIN_BUILD_JOBS:-4}
[[ "$jobs" =~ ^[1-4]$ ]]
root="$WORK/kde-rodin-components"
[[ ! -e "$root" ]]; mkdir -p "$root"
# CI checkout can have a different owner in the container. Scoped read-only
# safe.directory override, never a global config change.
checkout_sha=$(git -c safe.directory="$ROOT" -C "$ROOT" rev-parse HEAD)
[[ "$checkout_sha" =~ ^[0-9a-f]{40}$ && "$checkout_sha" == "${GITHUB_SHA:?CI checkout pin}" ]]
note "scope=KDE_Rodin_elf_candidates_ONLY selected=${labels[*]} source_commit=$checkout_sha builder_image=menci/archlinuxarm@sha256:b987697b6c21c9dd1ae4918ab7e71ce3e6e7ba727b213f4e6bdd22415c9bf031"
if ((linker_retry)); then
    note 'linker_retry=explicit_-Wl,--as-needed; settings_and_colors_only; run_52981647505_other_targets_not_rebuilt'
fi
note 'runtime=NOT_BUILT; dsi=NOT_TESTED; no rebuild of KWin, mobileshellplugin, Qt or KDE frameworks'
# Preserve complete per-component artifacts and version diagnostics if a
# later target fails. A partial job never claims the five-target result.
report_exit() {
    local rc=$?
    local label
    { printf 'exit_code=%s\n' "$rc"
      if ((rc == 0)); then echo status=COMPLETE_COMPILED_CANDIDATES; else echo status=INCOMPLETE; fi
      for label in "${labels[@]}"; do
          if [[ -s "$DIST/$label/$label-aarch64-alarm.tar.zst" && -s "$DIST/$label/SHA256SUMS" ]]; then
              printf '%s=COMPILED_CANDIDATE_ONLY\n' "$label"
          else
              printf '%s=NOT_DELIVERED\n' "$label"
          fi
      done
    } > "$DIST/STATUS"
}
trap report_exit EXIT

# Stock ALARM build dependencies are isolated in the throw-away CI container.
# No system package, stock Mesa, machine rootfs or library is copied to output.
# Installing the four stock packages ensures their CMake development interfaces
# are available to each subproject (e.g. LibKWorkspace needed by Mobile).
group 'ALARM compiler and CMake prerequisites (disposable CI only)'
pacman -S --noconfirm --needed     plasma-mobile plasma-settings plasma-workspace kinfocenter     cmake ninja extra-cmake-modules ccache python patch binutils zstd     plasma-wayland-protocols vulkan-headers wayland-protocols     qt6-tools qt6-graphs qt6-location qt6-positioning qt6-shadertools     qcoro kirigami-addons kdoctools     libqalculate libcanberra libksysguard xcb-util xcb-util-image xcb-util-cursor     libdrm libxcrypt systemd-libs icu
endgroup

# Record the actual resolved packages even if a pin now differs.
pacman -Q | LC_ALL=C sort > "$DIST/PACKAGES.txt"

# Match the already-proven public QRC cohort and target package generations.
# Fail closed before compilation if the rolling repositories changed. New
# cohorts need a separately reviewed lock and exact target ABI admission.
require_version() {
    local package=$1 expected=$2 actual
    actual=$(pacman -Q "$package" | awk '{print $2}')
    [[ "$actual" == "$expected" ]] || {
        printf 'ABI_BUILD_COHORT_DRIFT: %s expected=%s actual=%s\n' "$package" "$expected" "$actual" >&2; exit 65;
    }
    note "build_package=$package $actual"
}
require_version gcc 16.1.1+r12+g301eb08fa2c5-1
require_version glibc 2.43+r22+g8362e8ce10b2-2
require_version qt6-base 6.12.1-2
require_version qt6-declarative 6.12.1-1
require_version libdrm 2.4.134-1
require_version plasma-mobile 6.8.4-1
require_version plasma-workspace 6.8.4-1
require_version plasma-settings 26.12.0-1
require_version kwin 6.8.4-3
require_version libplasma 6.8.4-1
for p in extra-cmake-modules kcmutils kcoreaddons ki18n kservice solid kwindowsystem; do
    require_version "$p" 6.33.0-1
done
require_version kirigami-addons 1.16.2-1
packages_sha=$(sha256sum "$DIST/PACKAGES.txt" | cut -d' ' -f1)

fetch_exact() {
    local name=$1 pin=$2
    local src="$root/$name"
    [[ "$pin" =~ ^[0-9a-f]{40}$ && ! -e "$src" ]]
    git init -q "$src"
    git -C "$src" remote add origin "https://github.com/KDE/$name.git"
    git -C "$src" fetch -q --depth 1 origin "$pin"
    git -C "$src" checkout -q --detach FETCH_HEAD
    [[ "$(git -C "$src" rev-parse HEAD)" == "$pin" ]]
    # The four inspected CMake trees do not require a generated dependency
    # fetched at build time. Refuse a new gitlink rather than follow a new ref.
    if git -C "$src" ls-files -s | grep '^160000 ' > /dev/null; then
        echo "unreviewed upstream gitlink: $name" >&2; exit 66
    fi
    note "source=$name $pin"
}

apply_exact() {
    local src=$1 patch_file=$2
    patch --batch --fuzz=0 --dry-run -d "$src" -p1 < "$ROOT/$patch_file"
    patch --batch --fuzz=0 -d "$src" -p1 < "$ROOT/$patch_file"
    note "patch=$patch_file sha256=$(sha256sum "$ROOT/$patch_file" | cut -d' ' -f1)"
}

configure() {
    local src=$1 build=$2; shift 2
    local -a link_flags=()
    if ((linker_retry)); then
        link_flags+=('-DCMAKE_EXE_LINKER_FLAGS=-Wl,--as-needed'
                     '-DCMAKE_SHARED_LINKER_FLAGS=-Wl,--as-needed'
                     '-DCMAKE_MODULE_LINKER_FLAGS=-Wl,--as-needed')
    fi
    cmake -S "$src" -B "$build" -G Ninja         -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr         -DKDE_INSTALL_LIBEXECDIR=lib -DBUILD_TESTING=OFF         -DCMAKE_C_COMPILER_LAUNCHER=ccache -DCMAKE_CXX_COMPILER_LAUNCHER=ccache         "${link_flags[@]}" "$@"
}
compile() {
    local build=$1; shift
    local -a verbose=()
    if ((linker_retry)); then verbose+=(--verbose); fi
    cmake --build "$build" --parallel "$jobs" "${verbose[@]}" --target "$@"
}

# Existing QML registration embeds each modified UI in its component ELF.
# Produce that exact ELF only, not full cmake install / unrelated system files.
# Inventory raw ELF dynamic/versioned imports; ABI is admitted later against
# the owner-authorized exact target root, never the disposable runner.
component() {
    local label=$1 name=$2 pin=$3 build=$4 file=$5 dest=$6 patch_file=$7
    local stage="$root/stage-$label" out="$DIST/$label"
    local -a matches
    mapfile -t matches < <(find "$build" -type f -name "$file" -print)
    [[ ${#matches[@]} == 1 && -s "${matches[0]}" ]]
    mkdir -p "$stage" "$out"
    readelf -h "${matches[0]}" | grep -q 'Machine:.*AArch64'
    install -Dm755 "${matches[0]}" "$stage/$dest"
    (cd "$stage"; sha256sum "$dest") > "$out/FILES.sha256"
    readelf -WhdV --dyn-syms "$stage/$dest" > "$out/ELF.txt"
    if ((linker_retry)); then
        readelf -Wd "$stage/$dest" | sed -n 's/.*(NEEDED).*\[\([^]]*\)\].*/\1/p' | LC_ALL=C sort > "$out/NEEDED.txt"
    fi
    printf 'source=https://github.com/KDE/%s.git\nsource_commit=%s\npatch=%s\npatch_sha256=%s\npackages_sha256=%s\nelf=%s\nscope=COMPILED_CANDIDATE_ONLY\nabi=NOT_TESTED_ON_TARGET\ndsi=NOT_TESTED\n'         "$name" "$pin" "$patch_file" "$(sha256sum "$ROOT/$patch_file" | cut -d' ' -f1)" "$packages_sha" "$dest" > "$out/BUILDINFO"
    if [[ "$label" == navigation ]]; then
        mkdir "$out/licenses"
        # Original Tyson Tan assets are embedded in the KCM; keep attribution.
        cp "$root/plasma-mobile/kcms/navigation/ui/images/"*.license "$out/licenses/"
        cp "$root/plasma-mobile/LICENSES/CC-BY-SA-4.0.txt" "$out/licenses/"
        (cd "$root/plasma-mobile/kcms/navigation/ui"; sha256sum images/*.png images/*.license) > "$out/ASSETS.sha256"
    fi
    # Copy original upstream relevant license text beside sources/receipts;
    # candidate bytes remain separated from source licensing documents.
    mkdir -p "$out/upstream-licenses"
    [[ -d "$root/$name/LICENSES" ]]
    find "$root/$name/LICENSES" -maxdepth 1 -type f -name '*.txt' -exec cp -t "$out/upstream-licenses" {} +
    tar --sort=name --owner=0 --group=0 --numeric-owner --mtime='@1798704000' --zstd -C "$stage" -cf "$out/$label-aarch64-alarm.tar.zst" "$dest"
    (cd "$out"; sha256sum "$label-aarch64-alarm.tar.zst" > SHA256SUMS)
    note "artifact=$label $dest $(sha256sum "$stage/$dest" | cut -d' ' -f1)"
}

settings_pin=cad1ef84a6780464fa2aa589667904821f9d3979
mobile_pin=31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0
workspace_pin=11d97cc50dbfdbaead5b41d2145e26e1e4735d6f
info_pin=d3896473584bce73b3de3db8d4aab691342b8a80
settings_patch=patches/plasma-settings/0001-rodin-settings-touch-targets.patch
nav_patch=patches/plasma-mobile/0006-navigation-raster-tutorial.patch
folio_patch=patches/plasma-mobile/0007-folio-handset-drawer.patch
colors_patch=patches/plasma-workspace/0001-colors-handset-touch-targets.patch
info_patch=patches/kinfocenter/0001-rodin-device-facts.patch

group 'Settings (one executable, #59)'
fetch_exact plasma-settings "$settings_pin"
apply_exact "$root/plasma-settings" "$settings_patch"
configure "$root/plasma-settings" "$root/settings-build"
compile "$root/settings-build" plasma-settings
component settings plasma-settings "$settings_pin" "$root/settings-build" plasma-settings usr/bin/plasma-settings "$settings_patch"
endgroup

if ((! linker_retry)); then
group 'Navigation + Folio (one configure, two targets, #8 and #4)'
fetch_exact plasma-mobile "$mobile_pin"
apply_exact "$root/plasma-mobile" "$nav_patch"
apply_exact "$root/plasma-mobile" "$folio_patch"
configure "$root/plasma-mobile" "$root/mobile-build"
compile "$root/mobile-build" kcm_navigation org.kde.plasma.mobile.homescreen.folio
component navigation plasma-mobile "$mobile_pin" "$root/mobile-build" kcm_navigation.so usr/lib/qt6/plugins/plasma/kcms/systemsettings/kcm_navigation.so "$nav_patch"
component folio plasma-mobile "$mobile_pin" "$root/mobile-build" org.kde.plasma.mobile.homescreen.folio.so usr/lib/qt6/plugins/plasma/applets/org.kde.plasma.mobile.homescreen.folio.so "$folio_patch"
endgroup

fi

group 'Colors (workspace KCM only, #49 / #132)'
fetch_exact plasma-workspace "$workspace_pin"
apply_exact "$root/plasma-workspace" "$colors_patch"
configure "$root/plasma-workspace" "$root/workspace-build"
compile "$root/workspace-build" kcm_colors
component colors plasma-workspace "$workspace_pin" "$root/workspace-build" kcm_colors.so usr/lib/qt6/plugins/plasma/kcms/systemsettings/kcm_colors.so "$colors_patch"
endgroup

if ((! linker_retry)); then
group 'About device (KInfoCenter KCM only, #14 / #140)'
fetch_exact kinfocenter "$info_pin"
apply_exact "$root/kinfocenter" "$info_patch"
configure "$root/kinfocenter" "$root/info-build" -DBUILD_DOC=OFF
compile "$root/info-build" kcm_about-distro
component about kinfocenter "$info_pin" "$root/info-build" kcm_about-distro.so usr/lib/qt6/plugins/plasma/kcms/kcm_about-distro.so "$info_patch"
endgroup

fi
for label in "${labels[@]}"; do [[ -s "$DIST/$label/$label-aarch64-alarm.tar.zst" ]]; done
(cd "$DIST"; sha256sum PACKAGES.txt */*-aarch64-alarm.tar.zst > SHA256SUMS)
if ((linker_retry)); then
    # Actual historical read-only rootfs DT_NEEDED sets from the owner-side
    # receipt for run 52981647505. This checks only direct dependencies; the
    # independent full target-side ABI admission remains required.
    mismatch=0
    for label in "${labels[@]}"; do
        expected="$ROOT/packaging/ci/kde-rodin-baseline-needed-$label.txt"
        if diff -u "$expected" "$DIST/$label/NEEDED.txt" > "$DIST/$label/NEEDED.diff"; then
            echo MATCH > "$DIST/$label/NEEDED.status"
        else
            mismatch=1
            echo DRIFT > "$DIST/$label/NEEDED.status"
            cat "$DIST/$label/NEEDED.diff"
        fi
    done
    ((mismatch == 0)) || exit 67
fi
note "Selected candidate ELF artifacts compiled: ${labels[*]}; require independent ABI closure, actual application loading and DSI."
