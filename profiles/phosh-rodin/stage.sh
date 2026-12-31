#!/usr/bin/env bash
# Stage only in a packaging tree. Never install on the running user's machine.
set -euo pipefail
p=$(cd -- "$(dirname -- "$0")" && pwd)
mode=alpm
case "${1-}" in
    --bundle-legacy) mode=legacy; shift ;;
    --alpm) shift ;;
    --*) echo "usage: stage.sh [--alpm|--bundle-legacy] STAGING_ROOT" >&2; exit 2 ;;
esac
[[ $# == 1 && -n $1 && $(realpath -m "$1") != / ]] || exit 2
target=$(realpath -m "$1")/usr
dst=$target/share/phosh-rodin
mkdir -p "$dst"
install -Dm755 "$p/bin/session" "$target/lib/phosh-rodin/session"
install -Dm644 "$p/bin/session-locale" "$target/lib/phosh-rodin/session-locale"
install -Dm755 "$p/bin/places.py" "$target/lib/phosh-rodin/places.py"
install -Dm755 "$p/bin/panel-probe.py" "$target/lib/phosh-rodin/panel-probe.py"
# Only the explicitly requested historical standalone tar owns these files.
# Co-installable ALPM mode leaves them exclusively to rodin-host-capabilities.
if [[ $mode == legacy ]]; then
    python3 "$p/stage-contract.py" "$1"
fi
install -Dm755 "$p/bin/setup.py" "$target/lib/phosh-rodin/setup.py"
install -Dm644 "$p/data/session.desktop" "$target/share/wayland-sessions/phosh-rodin.desktop"
install -m644 "$p/data/"{phoc.ini,dconf-profile,lockscape.svg} "$dst/"
db=$(mktemp -d); trap 'rm -rf -- "$db"' EXIT
install -m644 "$p/data/settings" "$db/00-rodin"
dconf compile "$dst/defaults" "$db"
