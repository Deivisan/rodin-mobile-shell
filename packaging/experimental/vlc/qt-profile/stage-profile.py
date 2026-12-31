#!/usr/bin/env python3
"""Assemble a NEW disposable package root. Does not start, install, or fetch."""
import argparse
from pathlib import Path
import runpy
import shutil
import tempfile

here = Path(__file__).resolve().parent
mod = runpy.run_path(str(here/"vlc-rodin"))

def stage(sdk, providers, out):
    if out.exists() or out.is_symlink() or not out.parent.is_dir():
        raise ValueError("output must be a new path beneath an existing directory")
    mod["verify_file"](sdk/"lib/libvlccore.so.9.0.1", mod["CORE_SHA"])
    # Consume only outputs of the two reviewed prior build scripts. Their
    # directories also contain C/XML build intermediates, which must not ship.
    with tempfile.TemporaryDirectory(prefix=".rodin-vlc-", dir=out.parent) as temp:
        tree = Path(temp)/"root"
        app = tree/"usr/lib/rodin-vlc-qt"
        dest = app/"plugins"; dest.mkdir(parents=True)
        for name, source in zip(mod["PLUGINS"], providers, strict=True):
            mod["verify_file"](source,mod["PLUGINS"][name])
            shutil.copyfile(source,dest/name); (dest/name).chmod(0o644)
        mod["verify_plugins"](dest)
        shutil.copyfile(here/"vlc-rodin",app/"vlc-rodin"); (app/"vlc-rodin").chmod(0o755)
        desktop = tree/"usr/share/rodin-mobile/applications/vlc.desktop"
        desktop.parent.mkdir(parents=True)
        shutil.copyfile(here/"vlc.desktop",desktop); desktop.chmod(0o644)
        # Atomic publish without silently replacing even an existing empty dir.
        out.mkdir(mode=0o755)
        try:
            (tree/"usr").rename(out/"usr")
        except BaseException:
            out.rmdir()
            raise

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("sdk_usr", "stable_plugin", "shm_plugin", "new_pkgroot"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    try: stage(a.sdk_usr,[a.stable_plugin,a.shm_plugin],a.new_pkgroot)
    except (OSError,ValueError) as ex: p.exit(2,f"VLC-Rodin: {ex}\n")
