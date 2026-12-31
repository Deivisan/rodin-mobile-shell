#!/usr/bin/env python3
"""Stage pinned cross compiler and minimal ALARM sysroot into an empty directory."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import urllib.request

LOCK = json.loads(Path(__file__).with_name("toolchain-lock.json").read_bytes())


def fetch(url, p, digest, size):
    urllib.request.urlretrieve(url, p)
    if p.stat().st_size != int(size) or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
        raise ValueError(f"archive verification failed: {p.name}")


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("root", type=Path)
    a = args.parse_args()
    root = a.root.resolve()
    if root == Path("/") or not root.is_dir() or any(root.iterdir()):
        raise ValueError("existing empty private staging directory required")
    sysroot = root / "sysroot"
    sysroot.mkdir()
    archive = root / "archive"
    archive.mkdir()
    for name, r in LOCK["alarm"].items():
        p = archive / r["file"]
        fetch(f"https://de3.mirror.archlinuxarm.org/aarch64/{r['repo']}/{p.name}", p, r["sha256"], r["bytes"])
        if name == "filesystem":
            subprocess.run(["tar", "-xf", str(p), "-C", str(sysroot), "bin", "lib", "sbin"], check=True)
        else:
            subprocess.run(["tar", "-xf", str(p), "-C", str(sysroot),
                            "--exclude=.BUILDINFO", "--exclude=.MTREE", "--exclude=.PKGINFO", "--exclude=.INSTALL"], check=True)
    for key, subdir in (("debian_trixie", "gcc"), ("debian_forky", "binutils")):
        target = root / subdir
        target.mkdir()
        for r in LOCK[key]["packages"].values():
            p = archive / Path(r["Filename"]).name
            fetch("https://deb.debian.org/debian/" + r["Filename"], p, r["SHA256"], r["Size"])
            subprocess.run(["dpkg-deb", "-x", str(p), str(target)], check=True)
    print("CROSS_INPUTS_STAGED_ONLY")


if __name__ == "__main__":
    main()
