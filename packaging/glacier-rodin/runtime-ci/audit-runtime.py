#!/usr/bin/env python3
"""Verify actual source-built ELF closure against the *disposable OBS CI* library set."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

runtime, out = map(lambda x: Path(x).resolve(), sys.argv[1:])
env = {**os.environ, "LD_LIBRARY_PATH": str(runtime / "usr/lib64"), "LC_ALL": "C"}
rows = []
links = []
for f in sorted(runtime.rglob("*")):
    if f.is_symlink():
        if Path(f.readlink()).is_absolute() or not f.resolve().is_relative_to(runtime):
            raise ValueError(f"unsafe stage symlink {f}")
        links.append({"path": str(f.relative_to(runtime)), "target": str(f.readlink())})
        continue
    if not f.is_file():
        continue
    rel = str(f.relative_to(runtime))
    # Never import donor runtime ELF or system services into this artifact.
    if rel.startswith("etc/") or ".service" in f.name or f.suffix in (".socket", ".mount", ".target"):
        raise ValueError(f"unexpected host config/service {rel}")
    sha = hashlib.sha256(f.read_bytes()).hexdigest()
    if f.read_bytes()[:4] != b"\x7fELF":
        continue
    header = subprocess.check_output(["readelf", "-h", f], text=True, env=env)
    if not re.search(r"Machine:\s+AArch64", header):
        raise ValueError(f"wrong ELF machine {rel}")
    dynamic = subprocess.check_output(["readelf", "-d", f], text=True, env=env)
    if "(RPATH)" in dynamic or "(RUNPATH)" in dynamic:
        raise ValueError(f"unexpected ELF search path {rel}")
    resolved = subprocess.run(["ldd", "-r", f], text=True, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, env=env, timeout=30)
    if resolved.returncode or re.search(r"not found|undefined symbol", resolved.stdout):
        raise ValueError(f"unresolved OBS reference ELF {rel}:\n{resolved.stdout}")
    # No ELF may silently use the preinstalled donor lipstick or Glacier lib.
    for line in resolved.stdout.splitlines():
        if re.match(r"\s*lib(lipstick-qt6|glacierhomesearch)\.so", line):
            if f"=> {runtime}/usr/lib64/" not in line:
                raise ValueError(f"donor fallback {rel}: {line}")
    rows.append({"file": rel, "sha256": sha, "needed": re.findall(r"Shared library: \[(.*?)\]", dynamic),
                 "ldd_reference": resolved.stdout})
names = [r["file"] for r in rows]
for required in ("usr/bin/lipstick", "usr/lib64/liblipstick-qt6.so.1.1",
                 "usr/lib64/qt6/qml/org/nemomobile/lipstick/liblipstickplugin.so"):
    if not (runtime / required).is_file():
        raise ValueError(f"missing native component {required}")
# The SONAME may be a symlink, but a real source-built ELF at its target is mandatory.
assert any(n.startswith("usr/lib64/liblipstick-qt6.so.") for n in names)
assert "usr/bin/lipstick" in names
(out / "elf-reference-receipt.json").write_text(json.dumps({
    "status": "SOURCE_BUILT_OBS_REFERENCE_ELF_CLOSURE_PASS_ONLY",
    "native_alarm_runtime": "NOT_BUILT", "hardware": "NOT_TESTED",
    "elf": rows, "symlinks": links,
}, indent=2) + "\n")
