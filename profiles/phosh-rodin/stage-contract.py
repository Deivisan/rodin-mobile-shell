#!/usr/bin/env python3
"""Stage the canonical host producer (no execution); same files as the common contract."""
from hashlib import sha256
from pathlib import Path
import runpy
import subprocess
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
PIN = "4d7533226026ce39920d0e8d9b225347a771b4ba"
FILES = runpy.run_path(str(ROOT/"bin/panel-probe.py"))["CHECKSUMS"]


def stage(destination):
    destination = destination.resolve()
    if destination == Path("/"):
        raise ValueError("use a staging tree, not the running host")
    out = destination/"usr/share/rodin-host-capabilities"
    if not out.resolve().is_relative_to(destination):
        raise ValueError("contract directory leaves the staging tree")
    content = {}
    for name, digest in FILES.items():
        key = "hardware/rodin/" + name
        data = subprocess.run(["git","-C",ROOT.parents[1],"show",f"{PIN}:{key}"],
                              capture_output=True,check=False)
        if data.returncode == 0:
            b = data.stdout
        else:
            # A shallow build checkout may omit the pin. Fetch source bytes only.
            url=f"https://raw.githubusercontent.com/Deivisan/rodin-mobile-shell/{PIN}/{key}"
            with urlopen(url,timeout=12) as response:
                b=response.read(65537)
        if sha256(b).hexdigest()!=digest:
            raise ValueError(f"canonical contract mismatch: {name}")
        content[name]=b
    for name,b in content.items():
        p=out/name
        if p.is_symlink() or (p.exists() and p.read_bytes()!=b):
            raise ValueError(f"conflicting existing contract: {name}")
    out.mkdir(parents=True,exist_ok=True)
    for name,b in content.items():
        p=out/name
        if not p.exists():
            p.write_bytes(b)
            p.chmod(0o644)


if __name__=="__main__":
    if len(sys.argv)!=2:
        sys.exit("usage: stage-contract.py STAGING_ROOT")
    stage(Path(sys.argv[1]))
