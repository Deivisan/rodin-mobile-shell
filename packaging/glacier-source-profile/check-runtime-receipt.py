#!/usr/bin/env python3
"""Read a pacman -Q receipt only. Never install dependencies, execute a shell, or authorize runtime."""
import argparse
import json
from pathlib import Path

NECESSARY = ("qt6-base", "qt6-declarative", "qt6-wayland", "qt6-svg",
             "glib2", "glibc", "libgcc", "libstdc++", "bluez-qt",
             "mlite", "qt6-quickcontrols-nemo", "nemo-qml-plugin-configuration")


def evaluate(text, lock):
    packages = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        name, version = line.split()
        if name in packages:
            raise ValueError("Duplicate package in receipt")
        packages[name] = version
    failures = [f"{n}: expected {lock['alarm_candidates'][n]['version']}, got {packages.get(n, 'absent')}"
                for n in NECESSARY if packages.get(n) != lock["alarm_candidates"][n]["version"]]
    for prohibited in ("mesa", "libglvnd"):
        if prohibited in packages:
            failures.append(f"stock graphics provider present: {prohibited}")
    for needed in ("mesa-kbase-provider", "rodin-libglvnd"):
        if needed not in packages:
            failures.append(f"Rodin provider absent: {needed}")
    return {"candidate_package_lock": "MATCH" if not failures else "BLOCKED",
            "package_failures": failures,
            "runtime": "NOT_BUILT",
            "runtime_blockers": [
                "Glacier #94 ARM64 patched binary/closure has not been built",
                "Lipstick 1.8.0 and Qt6 Nemo missing providers not compiled for the target ABI",
                "Qt6 QML modules, D-Bus isolation, renderer, input and physical tests not proven",
            ],
            "launch_allowed": False}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pacman_q_receipt", type=Path)
    p.add_argument("--ownership", type=Path,
                   default=Path(__file__).with_name("runtime-ownership.json"))
    a = p.parse_args()
    print(json.dumps(evaluate(a.pacman_q_receipt.read_text(), json.loads(a.ownership.read_bytes())), indent=2))
    raise SystemExit(3)  # source-only even if the candidate package subset matches
