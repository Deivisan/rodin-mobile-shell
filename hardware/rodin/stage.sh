#!/usr/bin/env sh
# Intentional staging only: authorizing a UI install or enabling it is separate.
set -eu
[ "$#" -eq 1 ] && [ -d "$1" ] || { echo 'usage: stage.sh EXISTING_EMPTY_STAGING_DIRECTORY' >&2; exit 2; }
dest=$(cd "$1" && pwd -P)
[ "$dest" != "/" ] && [ -z "$(ls -A "$dest")" ] || { echo 'not an empty, non-root staging dir' >&2; exit 2; }
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
out=$dest/usr/share/rodin-host-capabilities
install -d "$out/adapters" "$dest/usr/share/rodin-host-capabilities/examples/rodin-host-status"
install -m 644 "$here"/catalog.json "$here"/presentation.py "$here"/export.py "$here"/export.schema.json "$out/"
install -m 644 "$here"/panel-profile.json "$here"/panel_geometry.py "$out/"
install -m 644 "$here"/adapters/HostCards.qml "$here"/adapters/gnome_cards.js "$here"/adapters/gtk_cards.py "$out/adapters/"
install -m 644 "$here"/../../plugins/noctalia/rodin-host-status/bar.luau "$here"/../../plugins/noctalia/rodin-host-status/plugin.toml "$out/examples/rodin-host-status/"
