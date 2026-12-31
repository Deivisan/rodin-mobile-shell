#!/usr/bin/env python3
"""CI candidate gates only: real payload/architecture/ownership, no display."""
from pathlib import Path, PurePosixPath
from hashlib import sha256
import os
import subprocess as sp
import sys

RUNTIME = {"usr/bin/phoc", "usr/lib/phosh/phosh", "usr/bin/phosh-osk-stevia"}
PAM = "etc/pam.d/phosh"
PROFILE = {
    "usr/lib/phosh-rodin/session",
    "usr/lib/phosh-rodin/session-locale",
    "usr/lib/phosh-rodin/panel-probe.py",
    "usr/share/phosh-rodin/defaults",
    "usr/share/wayland-sessions/phosh-rodin.desktop",
}
COMMON = "usr/share/rodin-host-capabilities/"


def out(*args, **kwargs):
    return sp.check_output(list(map(str, args)), stderr=sp.STDOUT,
                           text=True, **kwargs)


def gate(ok, message):
    if not ok:
        raise ValueError(message)


def info(archive):
    items = {}
    for line in out("bsdtar", "-xOf", archive, ".PKGINFO").splitlines():
        if " = " in line and not line.startswith("#"):
            key, val = line.split(" = ", 1)
            items.setdefault(key, []).append(val)
    return items


def files(archive):
    names = set()
    for raw in out("bsdtar", "-tf", archive).splitlines():
        path = PurePosixPath(raw)
        gate(not path.is_absolute() and ".." not in path.parts,
             f"unsafe path in {archive}: {raw}")
        if path.parts and path.parts[0] in ("usr", "etc") and not raw.endswith("/"):
            name = str(path)
            gate(name not in names, f"duplicate {name}")
            names.add(name)
    return names


def archives(native, profile):
    n, p = files(native), files(profile)
    ni, pi = info(native), info(profile)
    gate(ni.get("pkgname") == ["phosh-rodin-native"] and
         ni.get("pkgver") == ["0.59.0-1"] and ni.get("arch") == ["aarch64"],
         "incorrect runtime package metadata")
    gate(pi.get("pkgname") == ["phosh-rodin-profile"] and
         pi.get("pkgver") == ["0.1.0-2"] and pi.get("arch") == ["aarch64"],
         "incorrect profile package metadata")
    gate(RUNTIME | {PAM} <= n, "runtime payload incomplete")
    gate(PROFILE <= p and not n & p, "profile payload incomplete or owner overlap")
    gate(not any(f.startswith(COMMON) for f in n | p), "common owner overlap")
    gate({"phosh-rodin-native=0.59.0", "rodin-host-capabilities>=0.1.0"}
         <= set(pi["depend"]), "profile direct dependencies missing")
    gate({"mesa-kbase-provider", "rodin-libglvnd"} <= set(ni["depend"]),
         "native GPU provider dependencies missing")
    gate(not {"mesa", "llvm-libs", "libglvnd"} & set(ni["depend"]),
         "direct stock GPU dependency")
    gate({"phosh=0.59.0", "phoc=0.59.0", "stevia=0.59.0", "phosh-osk-provider"}
         <= set(ni["provides"]), "incomplete runtime provides metadata")
    for key in ("pkgname", "pkgver", "arch", "depend", "provides", "conflict"):
        for name, data in (("native", ni), ("profile", pi)):
            for value in data.get(key, []):
                print(f"{name}: {key} = {value}")
    print(f"ownership: {len(n)} native, {len(p)} profile, 0 collisions")


def stage(root):
    root = root.resolve()
    gate(root != Path("/"), "staging path required")
    for path in RUNTIME | {PAM}:
        gate((root / path).is_file(), f"missing {path}")
        gate(not (root / path).is_symlink(), f"unexpected symlink {path}")
    expected = b"#%PAM-1.0\n\nauth       include      system-local-login\naccount    include      system-local-login\nsession    include      system-local-login\n"
    gate((root / PAM).read_bytes() == expected, "PAM differs from authenticated distro file")
    elf_count = 0
    all_needed = set()
    env = dict(os.environ, LC_ALL="C",
               LD_LIBRARY_PATH=str(root / "usr/lib") + ":" + str(root / "usr/lib/phosh"))
    for path in sorted((root / "usr").rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        with path.open("rb") as f:
            if f.read(4) != b"\x7fELF":
                continue
        elf_count += 1
        rel = str(path.relative_to(root))
        header = out("readelf", "-h", path)
        gate("AArch64" in header and "ELF64" in header, f"not ARM64: {rel}")
        dynamic = out("readelf", "-d", path)
        needs = [s.split("[", 1)[1].split("]", 1)[0] for s in dynamic.splitlines() if "(NEEDED)" in s]
        all_needed.update(needs)
        if needs:
            resolved = out("ldd", path, env=env, timeout=15)
            gate("not found" not in resolved, f"unresolved libs (CI): {rel}\n{resolved}")
        print(f"{rel}: {', '.join(needs)}")
    for path in RUNTIME:
        with (root / path).open("rb") as f:
            gate(f.read(4) == b"\x7fELF", f"non-ELF runtime {path}")
    print(f"Validated {elf_count} ELF64 AArch64 payloads; NEEDED: {' '.join(sorted(all_needed))}")
    print("Link resolution checked in CI buildroot only, not Mesa-kbase/device ABI.")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[2] == "--stage":
        stage(Path(sys.argv[1]))
    elif len(sys.argv) == 4 and sys.argv[3] == "--archives":
        archives(*map(Path, sys.argv[1:3]))
    else:
        raise SystemExit("usage: check-phosh-native.py STAGE --stage | NATIVE PROFILE --archives")
