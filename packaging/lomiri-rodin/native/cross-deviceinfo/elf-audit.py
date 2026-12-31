#!/usr/bin/env python3
"""Inspect ELF machine, interpreter, NEEDED and version nodes without executing anything."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess


def readelf(*args):
    return subprocess.check_output(["readelf", *map(str, args)], text=True)


def needs(path, sysroot, pinned_runpaths=None):
    out = readelf("-d", path)
    extra = []
    if "RPATH" in out or "RUNPATH" in out:
        # Never allow new private artifacts to embed a search path. An official
        # sysroot library can use its existing private directory only with its
        # exact relative filename, binary digest and RUNPATH locked.
        try:
            relative = str(path.resolve().relative_to(sysroot.resolve()))
        except ValueError:
            relative = ""
        pin = (pinned_runpaths or {}).get(relative)
        values = re.findall(r"\(RUNPATH\).*?\[(.*?)\]", out)
        if ("(RPATH)" in out or not pin or values != [pin["runpath"]]
                or hashlib.sha256(path.read_bytes()).hexdigest() != pin["sha256"]):
            raise ValueError(f"unintended DT_RPATH/RUNPATH: {path.name}")
        for component in values[0].split(":"):
            if not component.startswith("/usr/lib/") or ".." in Path(component).parts:
                raise ValueError(f"unsafe pinned RUNPATH: {component}")
            folder = (sysroot / component.lstrip("/")).resolve()
            folder.relative_to((sysroot / "usr/lib").resolve())
            extra.append(folder)
    return re.findall(r"Shared library: \[(.*?)\]", out), extra


def versions(path):
    required, provided = {}, set()
    mode, dep = "", None
    for line in readelf("-V", path).splitlines():
        if line.startswith("Version definition section"):
            mode = "provided"
        elif line.startswith("Version needs section"):
            mode = "required"
        elif line.startswith("Version symbols section"):
            mode = ""
        if mode == "required":
            name = re.search(r"File: (\S+)\s+Cnt:", line)
            if name:
                dep = name.group(1)
                required.setdefault(dep, set())
            v = re.search(r"Name: (\S+)\s+Flags:", line)
            if v and dep:
                required[dep].add(v.group(1))
        elif mode == "provided":
            v = re.search(r"Name: (\S+)", line)
            if v:
                provided.add(v.group(1))
    return required, provided


def audit(stage, sysroot, relative=None, pinned_runpaths=None):
    prefix = stage / "opt/lomiri-rodin"
    relative = relative or ["bin/device-info", "lib/libdeviceinfo.so.0.2.0"]
    paths = []
    for entry in relative:
        path = prefix / entry
        try:
            path.resolve().relative_to(prefix.resolve())
        except ValueError:
            raise ValueError("audit path outside private prefix")
        paths.append(path)
    providers = [prefix / "lib", sysroot / "usr/lib"]
    result = []
    seen = {}
    pending = list(paths)
    while pending:
        item = pending.pop().resolve()
        if item in seen:
            continue
        if "AArch64" not in readelf("-h", item):
            raise ValueError(f"wrong machine: {item.name}")
        imports, extra = needs(item, sysroot, pinned_runpaths)
        required, _ = versions(item)
        for dep in set(imports) | set(required):
            if "/" in dep:
                raise ValueError("bad SONAME")
            available = next((root / dep for root in providers + extra if (root / dep).is_file()), None)
            if not available:
                raise ValueError(f"missing transitive provider {dep}")
            _, declared = versions(available)
            missing = required.get(dep, set()) - declared
            if missing:
                raise ValueError(f"transitive {dep} missing versions {sorted(missing)}")
            pending.append(available)
        seen[item] = {"file": item.name, "needed": imports}
    for path in paths:
        if "AArch64" not in readelf("-h", path):
            raise ValueError(f"wrong machine: {path.name}")
        imports, extra = needs(path, sysroot, pinned_runpaths)
        required, _ = versions(path)
        # Resolve all direct deps from only the staged prefix or prescribed sysroot.
        for dep in set(imports) | set(required):
            if "/" in dep:
                raise ValueError("invalid SONAME")
            available = next((root / dep for root in providers + extra if (root / dep).is_file()), None)
            if not available or "AArch64" not in readelf("-h", available):
                raise ValueError(f"missing ARM64 provider: {dep}")
            _, declared = versions(available)
            missing = required.get(dep, set()) - declared
            if missing:
                raise ValueError(f"{dep} missing versions {sorted(missing)}")
        elf = {"file": str(path.relative_to(prefix)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
               "machine": "AArch64", "needed": imports,
               "required_versions": {n: sorted(v) for n, v in required.items()}}
        interp = re.search(r"Requesting program interpreter: ([^\]]+)", readelf("-l", path))
        if interp:
            i = interp.group(1)
            if not (sysroot / i.lstrip("/")).is_file():
                raise ValueError("missing target interpreter")
            elf["interpreter"] = i
        result.append(elf)
    return {"status": "ELF_AND_VERSION_NODES_PASS_ONLY", "runtime": "NOT_TESTED",
            "binaries": result, "transitive_closure": sorted(seen.values(), key=lambda r: r["file"])}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", type=Path)
    p.add_argument("sysroot", type=Path)
    p.add_argument("--file", action="append", help="relative path inside private prefix (default DeviceInfo)")
    p.add_argument("--pinned-sysroot-runpaths", type=Path, help="optional exact system ELF path/digest/RUNPATH map")
    a = p.parse_args()
    pins = json.loads(a.pinned_sysroot_runpaths.read_bytes()) if a.pinned_sysroot_runpaths else None
    print(json.dumps(audit(a.stage.resolve(), a.sysroot.resolve(), a.file, pins), indent=2))
