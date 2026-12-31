#!/usr/bin/env bash
# Stage data and scripts only; the versioned runtime must be built separately.
set -euo pipefail
d="$(cd "$(dirname "$0")" && pwd)"
stage="$(realpath -m "${1:?temporary package staging directory}")"
[[ "$stage" != / ]] || { echo "Recuso gravar no sistema ativo" >&2; exit 2; }
# Optional, exact contract bytes provided by makepkg source checksums.
contract=()
if [[ $# == 2 ]]; then contract=("$2"); fi
[[ $# -le 2 ]] || exit 2
install -Dm644 "$d/assets/gnome-rodin.desktop" "$stage/usr/share/wayland-sessions/gnome-rodin.desktop"
install -Dm644 "$d/assets/91_gnome_rodin.gschema.override" "$stage/usr/share/glib-2.0/schemas/91_gnome_rodin.gschema.override"
install -Dm644 "$d/assets/horizonte.svg" "$stage/usr/share/backgrounds/gnome-rodin/horizonte.svg"
install -Dm644 "$d/assets/gnome-rodin-backgrounds.xml" "$stage/usr/share/gnome-background-properties/gnome-rodin.xml"
install -Dm755 "$d/rodin-display.py" "$stage/usr/bin/gnome-rodin-display"
install -Dm755 "$d/doctor.py" "$stage/usr/bin/gnome-rodin-doctor"
python3 "$d/stage-readout.py" "$stage" "${contract[@]}"
