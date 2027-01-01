#!/usr/bin/env python3
"""Admit the optional exact VLC overlay in the private Plasma session only."""
import argparse
import hashlib
import os
from pathlib import Path
import runpy
import sys

PROFILE = Path(__file__).resolve().parents[1] / "packaging/experimental/vlc/qt-profile"
STOCK = "/usr/share"
VLC_XDG = "/usr/share/rodin-mobile:" + STOCK


def regular(path):
    if path.is_symlink() or not path.is_file() or path.resolve() != path:
        raise ValueError("VLC overlay has a non-regular or linked file: " + path.name)
    return path


def exact_directory(path, names):
    if path.is_symlink() or not path.is_dir() or path.resolve() != path:
        raise ValueError("VLC overlay has a non-directory or linked path: " + path.name)
    if {p.name for p in path.iterdir()} != set(names):
        raise ValueError("VLC overlay has unexpected or missing entries: " + path.name)


def digest(path):
    with regular(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def xdg_dirs(usr):
    usr = Path(usr).resolve(strict=True)
    app = usr / "share/rodin-mobile/applications/vlc.desktop"
    # Not installing an overlay is valid; never prefix a missing data root.
    if not os.path.lexists(app):
        return STOCK

    # Prefixing a whole XDG data directory is safe only if it contains the
    # vetted application entry and no other XDG services, apps or data.
    exact_directory(app.parent.parent, {"applications"})
    exact_directory(app.parent, {"vlc.desktop"})
    private = usr / "lib/rodin-vlc-qt"
    exact_directory(private, {"plugins", "vlc-rodin"})

    # Reuse the checked-in profile's exact pins rather than inventing a second
    # plugin manifest. The assembler carries both of these source references.
    reference = PROFILE / "vlc-rodin"
    mod = runpy.run_path(str(reference))
    if digest(app) != digest(PROFILE / "vlc.desktop"):
        raise ValueError("VLC desktop entry differs from the vetted profile")
    launcher = private / "vlc-rodin"
    if digest(launcher) != digest(reference) or not launcher.stat().st_mode & 0o111:
        raise ValueError("VLC launcher differs from the vetted executable")
    exact_directory(private / "plugins", mod["PLUGINS"])
    for name, sha in mod["PLUGINS"].items():
        if digest(private / "plugins" / name) != sha:
            raise ValueError("VLC plugin differs: " + name)
    if digest(usr / "lib/libvlccore.so.9.0.1") != mod["CORE_SHA"]:
        raise ValueError("VLC base core differs from the vetted profile")
    return VLC_XDG


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("usr", type=Path, help="already verified read-only usr union")
    args = parser.parse_args()
    try:
        print(xdg_dirs(args.usr))
    except (OSError, ValueError) as ex:
        sys.exit("VLC-Rodin private desktop rejected: " + str(ex))


if __name__ == "__main__":
    main()
