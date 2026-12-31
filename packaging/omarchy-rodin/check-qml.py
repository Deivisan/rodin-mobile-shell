#!/usr/bin/env python3
"""Byte-compile the exact QML in a prepared Omarchy-Rodin overlay, off-device.

No compositor, network, plugins, QML code or phone services are started. This
catches parser/bytecode errors; it cannot check runtime type resolution, shell
behavior, GPU performance or DSI. Bytecode is temporary, never installed.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def check(profile, compiler=None):
    pin = json.loads((HERE / "sources.json").read_text())
    root = Path(profile).resolve(strict=True)
    manifest = {k: v["profile_sha256"] for k, v in pin["files"].items() if k.endswith(".qml")}
    inputs = []
    for name, expected in sorted(manifest.items()):
        path = (root / name).resolve(strict=True)
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError("Invalid overlay path: " + name)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("Input does not match the Rodin profile: " + name)
        inputs.append(path)
    # Never install Qt or fetch a compiler as a side effect of checking.
    compiler = (compiler or os.getenv("RODIN_QMLCACHEGEN") or shutil.which("qmlcachegen")
                or next((p for p in ("/usr/lib/qt6/libexec/qmlcachegen", "/usr/lib/qt6/bin/qmlcachegen")
                         if os.access(p, os.X_OK)), None))
    if not compiler:
        raise ValueError("Qt 6 qmlcachegen not found; pass --compiler or RODIN_QMLCACHEGEN")
    version = subprocess.check_output([compiler, "--version"], text=True, stderr=subprocess.STDOUT,
                                      timeout=10).strip()
    if not version.startswith("qmlcachegen 6."):
        raise ValueError("Expected Qt 6 qmlcachegen, found: " + version)
    with tempfile.TemporaryDirectory(prefix="omarchy-qml-") as temp:
        for index, source in enumerate(inputs):
            bytecode = Path(temp) / f"{index}.qmlc"
            subprocess.run([compiler, "--only-bytecode", "-o", str(bytecode), str(source)],
                           check=True, timeout=30)
            if not bytecode.is_file() or bytecode.stat().st_size == 0:
                raise ValueError("Missing bytecode for: " + str(source.relative_to(root)))
    return {"check": "QML bytecode", "compiler": version, "pinned_sources": len(inputs),
            "qml_files": sorted(manifest), "upstream_revision": pin["revision"], "scope": "offline/host",
            "not_tested": ["QML runtime imports", "Hyprland session", "physical touch", "DSI", "Mali"]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("profile", type=Path)
    ap.add_argument("--compiler", help="path to Qt 6 qmlcachegen")
    args = ap.parse_args()
    try:
        print(json.dumps(check(args.profile, args.compiler)))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        ap.exit(1, str(exc) + "\n")
