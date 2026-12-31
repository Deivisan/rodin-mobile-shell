#!/usr/bin/env python3
"""Offline actual ALPM archive ownership/rollback test, never installs."""
import hashlib
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile

profile, common = map(Path, sys.argv[1:3])
def paths(p):
    names=set()
    for line in subprocess.check_output(["tar","-tf",p],text=True).splitlines():
        q=PurePosixPath(line)
        if q.is_absolute() or ".." in q.parts:
            raise ValueError("unsafe archive member")
        if q.parts and q.parts[0]=="usr" and not line.endswith("/"):
            names.add(str(q))
    return names

a,b=paths(profile),paths(common)
assert not a&b, a&b
assert any(k.startswith("usr/share/rodin-host-capabilities/") for k in b)
assert not any(k.startswith("usr/share/rodin-host-capabilities/") for k in a)
info=subprocess.check_output(["tar","-xOf",profile,".PKGINFO"],text=True)
for line in ("depend = rodin-host-capabilities>=0.1.0","depend = phosh-rodin-native=0.59.0"):
    assert line in info.splitlines()

with tempfile.TemporaryDirectory(prefix="phosh-owner-") as temp:
    root=Path(temp)
    for p in (common,profile):
        # Tested packages only, explicit temp path and prior path check. No pacman install.
        subprocess.run(["tar","-xf",p,"-C",root],check=True)
    hashes={name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in b}
    for name in a:
        (root/name).unlink()
    assert hashes=={name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in b}
print("0 overlapping package files; profile-only removal preserves common owner bytes")
