#!/usr/bin/env python3
"""Fetch pinned ALARM Boost/deps and host-neutral cmake-extras into a private layer."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import urllib.request

lock = json.loads(Path(__file__).with_name("archive-lock.json").read_bytes())
cache, sysroot, extras = map(lambda p: Path(p).resolve(), sys.argv[1:])
for d in (cache, sysroot, extras):
    if not d.is_dir() or d == Path("/"):
        raise ValueError("private directories required")
for name, r in lock.items():
    archive = cache / r["file"]
    if not archive.exists():
        urllib.request.urlretrieve(f"https://de3.mirror.archlinuxarm.org/aarch64/{r['repo']}/{archive.name}", archive)
    if archive.stat().st_size != r["bytes"] or hashlib.sha256(archive.read_bytes()).hexdigest() != r["sha256"]:
        raise ValueError(f"bad archive: {archive.name}")
    target = extras if name == "cmake-extras" else sysroot
    subprocess.run(["tar", "-xf", str(archive), "-C", str(target),
                    "--exclude=.BUILDINFO", "--exclude=.MTREE", "--exclude=.PKGINFO", "--exclude=.INSTALL"], check=True)
