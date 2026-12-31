#!/usr/bin/env python3
"""Offline gates for a private native prefix, not an installer or an ABI emulator."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
LOCK = json.loads((HERE / "evidence/alarm-seed-lock.json").read_bytes())
FORBIDDEN_LIBS = re.compile(r"^(ld-linux.*|lib(c|pthread|m|dl|rt|stdc\+\+|gcc_s|EGL[^.]*|GL[^.]*|OpenGL|GLES[^.]*|gbm|vulkan[^.]*|LLVM[^.]*)\.so)(\..*)?$")


def packages(text):
    rows = {}
    for line in text.splitlines():
        name, version = line.split()
        if name in rows:
            raise ValueError("duplicate package")
        rows[name] = version
    return rows


def seed_errors(installed, profile):
    names = list(LOCK["core_build"])
    if profile == "qtmir":
        names += LOCK["qtmir_additional"]
    return [f"{n}: expected {LOCK['seed'][n]['version']}, got {installed.get(n, 'absent')}"
            for n in names if installed.get(n) != LOCK["seed"][n]["version"]]


def abi_errors(build, host, profile):
    names = list(LOCK["runtime_abi_floor"])
    if profile == "qtmir":
        names += ["qt5-base", "qt5-declarative", "qt5-wayland"]
    errors = [f"{n}: ABI lock {build.get(n, 'absent')} != host {host.get(n, 'absent')}"
              for n in names if n not in build or build[n] != host.get(n)]
    for name in ["mesa", "llvm-libs"]:
        if name in host:
            errors.append(f"stock graphics package in host: {name}")
    for name in ["mesa-kbase-provider", "rodin-libglvnd"]:
        if name not in host:
            errors.append(f"missing Rodin provider: {name}")
    # Matching versions are necessary, NOT sufficient: host GLVND/GBM and
    # mapped renderer receipts still need the actual nested smoke test.
    return errors


def stage_errors(dest, *, machine="AArch64"):
    errors = []
    dest = dest.resolve()
    prefix = dest / "opt/lomiri-rodin"
    if not prefix.is_dir() or prefix.is_symlink():
        return ["missing private install prefix"]
    for path in dest.rglob("*"):
        if path.is_dir() and not path.is_symlink():
            continue
        rel = path.relative_to(dest)
        try:
            path.relative_to(prefix)
        except ValueError:
            errors.append(f"outside prefix: {rel}")
            continue
        if (FORBIDDEN_LIBS.fullmatch(path.name) or "dri" in path.relative_to(prefix).parts
                or path.name.endswith("_dri.so") or "_icd" in path.name
                or path.name.startswith("ld.so.") or path.suffix in (".service", ".socket", ".mount")):
            errors.append(f"protected runtime or service: {rel}")
            continue
        if path.is_symlink():
            target = Path(path.readlink())
            if target.is_absolute():
                # Strict: even an absolute in-prefix symlink needs relocation proof.
                errors.append(f"absolute symlink: {rel}")
            else:
                try:
                    path.resolve().relative_to(prefix.resolve())
                except (ValueError, RuntimeError):
                    errors.append(f"escaping symlink: {rel}")
            continue
        if not path.is_file():
            errors.append(f"nonregular file: {rel}")
            continue
        with path.open("rb") as inp:
            is_elf = inp.read(4) == b"\x7fELF"
        if is_elf:
            result = subprocess.run(["readelf", "-h", str(path)], text=True, capture_output=True)
            if result.returncode or not any("Machine:" in line and line.strip().endswith(machine)
                                            for line in result.stdout.splitlines()):
                errors.append(f"wrong ELF machine: {rel}")
    return errors


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    for mode in ("seed", "abi"):
        f = sub.add_parser(mode)
        f.add_argument("profile", choices=("mir", "qtmir"))
        f.add_argument("build", type=Path)
        if mode == "abi":
            f.add_argument("host", type=Path)
    sub.add_parser("stage").add_argument("destdir", type=Path)
    args = p.parse_args()
    if args.action == "seed":
        errors = seed_errors(packages(args.build.read_text()), args.profile)
    elif args.action == "abi":
        errors = abi_errors(packages(args.build.read_text()), packages(args.host.read_text()), args.profile)
    else:
        errors = stage_errors(args.destdir)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        raise SystemExit(2)
    print(args.action.upper() + "_PREFLIGHT_PASS_ONLY")


if __name__ == "__main__":
    main()
