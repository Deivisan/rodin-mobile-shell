#!/usr/bin/env bash
# mutter-mobile + gnome-shell-mobile (o OSK do GNOME Mobile é o do próprio shell).
PRIMARY=gnome-shell-mobile
. "$(dirname "$0")/lib.sh"
install_deps "mutter gnome-shell" meson ninja git glib2-devel gobject-introspection python-docutils \
    sysprof wayland-protocols bash-completion gi-docgen asciidoc evolution-data-server \
    gnome-keybindings sassc
fetch mutter-mobile
fetch gnome-shell-mobile
bundle=gnome-mobile
recipe="$(git -c safe.directory="$ROOT" -C "$ROOT" rev-parse HEAD)"
[[ $recipe =~ ^[0-9a-f]{40}$ ]] || exit 2
if [[ -n ${GITHUB_SHA:-} ]]; then
    test "$recipe" = "$GITHUB_SHA"
fi
note "recipe=$recipe"
if [[ ${GNOME_RODIN:-0} == 1 ]]; then
    test "$(git -C "$WORK/mutter-mobile" rev-parse HEAD)" = de2880b1d52ed13ab6db3492738be6cb8d3ca683
    # The .27 pin knows top/bottom halves but its resize path assumes X/width.
    patch="$ROOT/configs/gnome-rodin/patch/mutter-portrait-split.patch"
    git -C "$WORK/mutter-mobile" apply --check "$patch"
    git -C "$WORK/mutter-mobile" apply "$patch"
    profile_stage="$STAGE"
    bundle=GNOME-Rodin
    if [[ ${GNOME_RODIN_SPLIT_PROFILE:-0} == 1 ]]; then
        profile_stage="$WORK/gnome-rodin-profile-stage"
        # The runtime tar can be made into an ALPM provider only after ABI,
        # dependency and stock-file ownership audit. Never install the tar in /.
        bundle=GNOME-Rodin-runtime
        note "profile=separate-stage"
    fi
    "$ROOT/configs/gnome-rodin/apply.sh" "$WORK/gnome-shell-mobile" "$profile_stage"
fi
meson_build mutter-mobile -Ddocs=false -Dinstalled_tests=false -Dtests=disabled
# O shell precisa enxergar o mutter recém-compilado no sistema (container descartável).
meson install -C "$WORK/mutter-mobile/build" --no-rebuild
meson_build gnome-shell-mobile -Dtests=false -Dman=false
if [[ "${bundle}" == GNOME-Rodin-runtime ]]; then
    # A reused STAGE from the legacy combined build or an upstream collision
    # must not be silently exported as a separate runtime provider.
    while IFS= read -r -d '' file; do
        path="${file#"$profile_stage"/}"
        if [[ -e "$STAGE/$path" || -L "$STAGE/$path" ]]; then
            echo "Runtime/perfil possuem o mesmo arquivo: $path" >&2
            exit 2
        fi
    done < <(find "$profile_stage" -type f -print0)
fi
package "$bundle"
