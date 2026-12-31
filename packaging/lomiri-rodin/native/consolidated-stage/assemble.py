#!/usr/bin/env python3
"""Extract only locked private stage members, no collision, traversal or services."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import sys
import tarfile

LOCK = json.loads(Path(__file__).with_name("artifact-lock.json").read_bytes())


def assemble(cache, dest, records=LOCK):
    cache, dest = cache.resolve(), dest.resolve()
    if not dest.is_dir() or any(dest.iterdir()):
        raise ValueError("empty private stage required")
    prefix = dest / "opt/lomiri-rodin"
    prefix.mkdir(parents=True)
    owners = {}
    for record in records:
        archive = cache / record["archive"]
        if archive.stat().st_size != record["bytes"] or hashlib.sha256(archive.read_bytes()).hexdigest() != record["sha256"]:
            raise ValueError(f"archive lock mismatch: {archive.name}")
        base = PurePosixPath(record["prefix"])
        count = 0
        with tarfile.open(archive, "r:gz") as source:
            for m in source:
                name = PurePosixPath(m.name)
                if name.is_absolute() or ".." in name.parts:
                    raise ValueError("unsafe archive member")
                try:
                    rel = name.relative_to(base)
                except ValueError:
                    continue
                if not rel.parts:
                    if not m.isdir():
                        raise ValueError("bad prefix")
                    continue
                out = prefix / str(rel)
                if m.isdir():
                    if out.is_symlink() or (out.exists() and not out.is_dir()):
                        raise ValueError(f"directory collision: {rel}")
                    if out.parent.resolve() != out.parent:
                        raise ValueError(f"symlink parent: {rel}")
                    out.mkdir(parents=True, exist_ok=True)
                    continue
                if out.exists() or out.is_symlink() or str(rel) in owners:
                    raise ValueError(f"provider collision: {rel}")
                if out.parent.resolve() != out.parent:
                    raise ValueError(f"symlink parent: {rel}")
                out.parent.mkdir(parents=True, exist_ok=True)
                if m.issym():
                    target = PurePosixPath(m.linkname)
                    if target.is_absolute():
                        raise ValueError(f"absolute symlink: {rel}")
                    (out.parent / str(target)).resolve().relative_to(prefix)
                    out.symlink_to(str(target))
                elif m.isfile():
                    with source.extractfile(m) as inp, out.open("xb") as dst:
                        shutil.copyfileobj(inp, dst)
                    out.chmod(m.mode & 0o777)
                else:
                    raise ValueError(f"unsupported archive member: {rel}")
                owners[str(rel)] = record["provider"]
                count += 1
        if not count:
            raise ValueError(f"empty provider: {record['provider']}")
    for k in owners:
        path = prefix / k
        if path.is_symlink() and not path.resolve().is_file():
            raise ValueError(f"dangling or invalid symlink: {k}")
    return {"status": "PRIVATE_STAGE_ASSEMBLED", "files": len(owners),
            "provider_counts": {n["provider"]: sum(x == n["provider"] for x in owners.values()) for n in records},
            "owners": dict(sorted(owners.items()))}


if __name__ == "__main__":
    print(json.dumps(assemble(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
