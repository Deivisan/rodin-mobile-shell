#!/usr/bin/env python3
"""Enforce the separately observed OBS reference cohort, not an ALARM package lock."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
LOCK = json.loads((HERE / "cohort-lock.json").read_bytes())


def verify_repomd(file):
    if hashlib.sha256(file.read_bytes()).hexdigest() != LOCK["repomd_sha256"]:
        raise ValueError("OBS_INDEX_CHANGED: refresh signed cohort in a new review, do not silently upgrade")
    return "OBS_INDEX_PIN_PASS"


def verify_packages(text):
    installed = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        name, version, arch = line.split()
        installed.setdefault(name, set()).add((version, arch))
    errors = []
    for name in LOCK["install_exact_nemo_packages"]:
        r = LOCK["packages"][name]
        expected = (f"{r['epoch']}:{r['version']}", r["arch"])
        if expected not in installed.get(name, set()):
            errors.append(f"{name}: expected {expected}; got {sorted(installed.get(name, set()))}")
    if errors:
        raise ValueError("OBS_COHORT_MISMATCH\n" + "\n".join(errors))
    return "OBS_PACKAGE_PIN_PASS"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("repomd", "packages", "install-list"))
    p.add_argument("file", type=Path, nargs="?")
    a = p.parse_args()
    if a.action == "repomd":
        print(verify_repomd(a.file))
    elif a.action == "packages":
        print(verify_packages(a.file.read_text()))
    else:
        for n in LOCK["install_exact_nemo_packages"]:
            print(n + "=" + LOCK["packages"][n]["version"])


if __name__ == "__main__":
    main()
