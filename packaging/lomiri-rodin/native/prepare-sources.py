#!/usr/bin/env python3
"""Fetch/check exact source files then unpack with Debian patches, no binary installation."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import urllib.request

HERE = Path(__file__).resolve().parent


def checked(path, record):
    return path.is_file() and path.stat().st_size == record["bytes"] and hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"]


def prepare(root, names):
    lock = json.loads((HERE / "evidence/sources-lock.json").read_bytes())
    if not root.is_dir() or root.resolve() == Path("/"):
        raise ValueError("provide a private existing work directory")
    archives, trees = root / "archives", root / "source"
    archives.mkdir(exist_ok=True)
    trees.mkdir(exist_ok=True)
    for name in names:
        source = lock["sources"][name]
        bundle = archives / name
        bundle.mkdir(exist_ok=True)
        for record in source["files"]:
            dest = bundle / record["file"]
            if dest.name != record["file"] or "/" in record["file"]:
                raise ValueError("invalid locked filename")
            if dest.exists() and not checked(dest, record):
                raise ValueError(f"bad existing file {dest.name}")
            if not dest.exists():
                partial = dest.with_suffix(dest.suffix + ".part")
                with urllib.request.urlopen(lock["base_url"] + source["directory"] + "/" + dest.name, timeout=30) as r, partial.open("xb") as out:
                    # Fail closed on oversized or truncated input.
                    remaining = record["bytes"] + 1
                    while remaining:
                        chunk = r.read(min(remaining, 1024 * 1024))
                        if not chunk:
                            break
                        out.write(chunk)
                        remaining -= len(chunk)
                if not checked(partial, record):
                    raise ValueError(f"sha/size mismatch {dest.name}")
                partial.rename(dest)
        dsc, = sorted(bundle.glob("*.dsc"))
        target = trees / name
        if target.exists():
            raise ValueError(f"source already exists: {name}; use a fresh workdir")
        subprocess.run(["dpkg-source", "--no-check", "-x", str(dsc), str(target)], check=True)
        receipt = {"name": name, "version": source["version"], "files": source["files"]}
        (target / ".rodin-source-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")


def main():
    lock = json.loads((HERE / "evidence/sources-lock.json").read_bytes())
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("workdir", type=Path)
    p.add_argument("names", nargs="+", choices=sorted(lock["sources"]))
    args = p.parse_args()
    prepare(args.workdir.resolve(), args.names)


if __name__ == "__main__":
    main()
