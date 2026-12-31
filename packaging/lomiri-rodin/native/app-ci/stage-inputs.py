#!/usr/bin/env python3
"""Extract exact prior open-source provider artifacts into a private staging directory."""
# SPDX-License-Identifier: MIT
import hashlib
import json
import sys
import tarfile
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
LOCK = json.loads((HERE / "toolkit-lock.json").read_bytes())["reused_inputs"]
PREFIX = "opt/lomiri-rodin"


def verify(path, record):
    if not path.is_file() or path.stat().st_size != record["bytes"]:
        raise ValueError(f"wrong input size: {path.name}")
    if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
        raise ValueError(f"wrong input hash: {path.name}")


def stage(kind, path, dest):
    verify(path, LOCK[kind])
    if dest.exists():
        raise ValueError("fresh input directory required")
    dest.mkdir(parents=True)
    with tarfile.open(path, "r:gz") as archive:
        members = []
        for member in archive.getmembers():
            name = PurePosixPath(member.name).as_posix()
            if name.startswith("/") or ".." in PurePosixPath(name).parts:
                raise ValueError(f"unsafe member {name}")
            if kind == "click":
                selected = name == PREFIX or name.startswith(PREFIX + "/")
            else:
                # API core is GLib C++; do not extract API28's Qt5 probe or Qt headers.
                paths = (PREFIX + "/include/lomiri-api/", PREFIX + "/lib/liblomiri-api.so")
                selected = name.startswith(paths) or name == paths[0].rstrip("/") or name == PREFIX + "/lib/pkgconfig/liblomiri-api.pc"
            if selected:
                members.append(member)
        archive.extractall(dest, members=members, filter="data")
    prefix = dest / PREFIX
    if kind == "api28":
        if hashlib.sha256((prefix / "lib/liblomiri-api.so.0.2").read_bytes()).hexdigest() != LOCK[kind]["core_elf_sha256"]:
            raise ValueError("wrong API core ELF")
    if kind == "click" and not (prefix / "lib/libclick-0.4.so.0.4.0").is_file():
        raise ValueError("missing Click library")


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in LOCK:
        raise SystemExit("usage: stage-inputs.py click|api28 ARCHIVE NEW_DIRECTORY")
    stage(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]))
