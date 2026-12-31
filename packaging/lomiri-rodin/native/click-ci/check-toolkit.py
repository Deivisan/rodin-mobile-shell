#!/usr/bin/env python3
"""Require exact ALARM toolkit receipt rather than silently rebuilding against a new ABI."""
import json
from pathlib import Path
import sys

LOCK=json.loads(Path(__file__).with_name("toolkit-lock.json").read_bytes())


def errors(text):
    installed={}
    for line in text.splitlines():
        if not line.strip():
            continue
        n,v=line.split()
        if n in installed:
            raise ValueError(f"duplicate package: {n}")
        installed[n]=v
    return [f"{n}: expected {r['version']}, got {installed.get(n,'absent')}"
            for n,r in LOCK["toolkit"].items() if installed.get(n)!=r["version"]]


if __name__ == "__main__":
    missing=errors(Path(sys.argv[1]).read_text())
    if missing:
        print("TOOLKIT_VERSION_CHANGED\n"+"\n".join(missing),file=sys.stderr)
        raise SystemExit(3)
    print("ALARM_CLICK_TOOLKIT_PINS_PASS")
