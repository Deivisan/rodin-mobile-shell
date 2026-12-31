#!/usr/bin/python3
"""First-login XDG places for Nautilus. Never overwrite an existing bookmarks list."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def seed_places():
    from gi.repository import GLib

    home = Path(GLib.get_home_dir())
    config = Path(GLib.get_user_config_dir())
    if not home.is_absolute() or not config.is_absolute():
        return
    bookmarks = config / "gtk-3.0/bookmarks"
    # Existing empty files and even dangling links are deliberate user state.
    if os.path.lexists(bookmarks) or os.path.lexists(home / ".gtk-bookmarks"):
        return
    if not os.path.lexists(config / "user-dirs.dirs"):
        updater = shutil.which("xdg-user-dirs-update")
        if not updater:
            print("Phosh-Rodin: instale xdg-user-dirs para inicializar Locais.", file=sys.stderr)
            return
        # No --force: honor the distro/locale and enabled=False. Never parse a
        # user's .dirs with a shell, or reinitialize an existing custom map.
        subprocess.run([updater], check=True, timeout=5)
    if not (config / "user-dirs.dirs").is_file():
        return

    uris = []
    seen = {home.resolve()}
    for kind in ("DOCUMENTS", "DOWNLOAD", "PICTURES"):
        value = GLib.get_user_special_dir(getattr(GLib.UserDirectory, "DIRECTORY_" + kind))
        if not value:
            continue
        place = Path(value)
        if not place.is_absolute() or not place.is_dir():
            continue
        identity = place.resolve()
        if identity in seen:
            continue
        seen.add(identity)
        uris.append(place.as_uri())
    if not uris:
        return

    bookmarks.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Publish complete contents; another session creating a file or symlink
    # between the initial check and link() wins. No existing inode is replaced.
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=bookmarks.parent) as temp:
        temp.write("\n".join(uris) + "\n")
        temp.flush()
        try:
            os.link(temp.name, bookmarks)
        except FileExistsError:
            pass


if __name__ == "__main__":
    try:
        seed_places()
    except (OSError, RuntimeError, ImportError, subprocess.SubprocessError) as err:
        print(f"Phosh-Rodin: Locais indisponíveis ({err}).", file=sys.stderr)
        sys.exit(1)
