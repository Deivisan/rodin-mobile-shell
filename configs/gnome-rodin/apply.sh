#!/usr/bin/env bash
# Only used in a disposable upstream build checkout; never call on a device.
set -euo pipefail
d="$(cd "$(dirname "$0")" && pwd)"
src="${1:?shell checkout}"; stage="${2:?staging dir}"
test "$(git -C "$src" rev-parse HEAD)" = a5f4520d6237747c8503a5f018e977dc5b6ada44
git -C "$src" apply --check "$d/patch/phone-input-privacy.patch"
git -C "$src" apply "$d/patch/phone-input-privacy.patch"
git -C "$src" apply --check "$d/patch/mobile-shell.patch"
git -C "$src" apply "$d/patch/mobile-shell.patch"
git -C "$src" apply --check "$d/patch/curated-launcher.patch"
git -C "$src" apply "$d/patch/curated-launcher.patch"
install -m644 "$d/rodinProfile.js" "$src/js/ui/rodinProfile.js"
git -C "$src" apply --check "$d/patch/quick-settings-bms.patch"
git -C "$src" apply "$d/patch/quick-settings-bms.patch"
install -m644 "$d/rodinBatteryReadout.js" "$src/js/ui/rodinBatteryReadout.js"
python3 "$d/apply-osk.py" "$src"
install -Dm644 "$d/assets/gnome-rodin.desktop" "$stage/usr/share/wayland-sessions/gnome-rodin.desktop"
install -Dm644 "$d/assets/91_gnome_rodin.gschema.override" "$stage/usr/share/glib-2.0/schemas/91_gnome_rodin.gschema.override"
install -Dm644 "$d/assets/horizonte.svg" "$stage/usr/share/backgrounds/gnome-rodin/horizonte.svg"
install -Dm644 "$d/assets/gnome-rodin-backgrounds.xml" "$stage/usr/share/gnome-background-properties/gnome-rodin.xml"
install -Dm755 "$d/rodin-display.py" "$stage/usr/bin/gnome-rodin-display"
install -Dm755 "$d/doctor.py" "$stage/usr/bin/gnome-rodin-doctor"
python3 "$d/stage-readout.py" "$stage"
