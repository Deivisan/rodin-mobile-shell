#!/usr/bin/env python3
"""Audit the ALPM profile and compare file ownership; never install packages."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

EXPECTED = {
    "usr/bin/gnome-rodin-display", "usr/bin/gnome-rodin-doctor",
    "usr/share/backgrounds/gnome-rodin/horizonte.svg",
    "usr/share/glib-2.0/schemas/91_gnome_rodin.gschema.override",
    "usr/share/gnome-background-properties/gnome-rodin.xml",
    "usr/share/gnome-rodin/host-capabilities/catalog.json",
    "usr/share/gnome-rodin/host-capabilities/export.py",
    "usr/share/gnome-rodin/host-capabilities/presentation.py",
    "usr/share/licenses/gnome-rodin-profile/NOTICE",
    "usr/share/wayland-sessions/gnome-rodin.desktop",
}


def tar(p, *opts):
    return subprocess.check_output(["bsdtar", *opts, str(p)])


def paths(package):
    names = tar(package, "-tf").decode().splitlines()
    return {n.removeprefix("./") for n in names if not n.endswith("/") and n.removeprefix("./") not in
            (".PKGINFO", ".BUILDINFO", ".MTREE") }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("profile", type=Path)
    p.add_argument("--compare", type=Path, nargs="*", default=[])
    p.add_argument("--stage", type=Path, help="independent profile-only staging from apply.sh")
    args = p.parse_args()
    names = paths(args.profile)
    if names != EXPECTED:
        raise ValueError(f"unexpected/missing profile files: {names ^ EXPECTED}")
    pkginfo = subprocess.check_output(["bsdtar", "-xOf", str(args.profile), ".PKGINFO"]).decode()
    for value in ("pkgname = gnome-rodin-profile", "arch = aarch64",
                  "pkgver = 51.2.mobile.27.r129-1",
                  "depend = gnome-rodin-runtime=51.2.mobile.27.r129-1"):
        if value not in pkginfo.splitlines():
            raise ValueError(f"missing metadata: {value}")
    if any(line.startswith(("provides = ", "conflict = ", "replaces = ")) for line in pkginfo.splitlines()):
        raise ValueError("profile cannot provide or replace a compositor")
    if ".INSTALL" in tar(args.profile, "-tf").decode().splitlines():
        raise ValueError("unexpected install script")
    for name in names:
        if args.stage and not name.startswith("usr/share/licenses/"):
            data = subprocess.check_output(["bsdtar", "-xOf", str(args.profile), name])
            if data != (args.stage / name).read_bytes():
                raise ValueError(f"profile payload differs from stage: {name}")
    overlap = {p.name: sorted(names & paths(p)) for p in args.compare}
    report = dict(profile=args.profile.name, files=len(names), overlap=overlap, same_stage=bool(args.stage),
                  runtime="NOT_ASSESSED_BY_PROFILE_AUDIT", install="REQUIRES_VERSIONED_RUNTIME")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 3 if any(overlap.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
