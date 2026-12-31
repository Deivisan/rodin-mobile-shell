#!/usr/bin/env python3
"""Verify cached or fetched ALARM Qt5 and Debian same-version host moc inputs."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import urllib.request

here = Path(__file__).resolve().parent
cache, sysroot, hosttools = map(lambda p: Path(p).resolve(), sys.argv[1:])
for d in (cache, sysroot, hosttools):
    if not d.is_dir() or d == Path("/"):
        raise ValueError("private staging directories required")


def download(item):
    kind, name, row = item
    archive = cache / Path(row["file"]).name
    if not archive.exists():
        url = (f"https://de3.mirror.archlinuxarm.org/aarch64/{row['repo']}/{archive.name}"
               if kind == "alarm" else f"https://deb.debian.org/debian/{row['file']}")
        urllib.request.urlretrieve(url, archive)
    if archive.stat().st_size != row["bytes"] or hashlib.sha256(archive.read_bytes()).hexdigest() != row["sha256"]:
        raise ValueError(f"bad archive: {name}")
    return kind, archive


jobs = [(kind, n, row) for kind in ("alarm", "host")
        for n, row in json.loads((here / f"{kind}-lock.json").read_bytes()).items()]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    for kind, archive in pool.map(download, jobs):
        if kind == "alarm":
            subprocess.run(["tar", "-xf", str(archive), "-C", str(sysroot),
                            "--exclude=.BUILDINFO", "--exclude=.MTREE",
                            "--exclude=.PKGINFO", "--exclude=.INSTALL"], check=True)
        else:
            subprocess.run(["dpkg-deb", "-x", str(archive), str(hosttools)], check=True)
