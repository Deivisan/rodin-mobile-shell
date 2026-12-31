#!/usr/bin/env python3
"""Transform only the audited fork revision; do not run upstream packaging hooks."""
from pathlib import Path
from hashlib import sha256
import sys

PINS = {
    "meson.build": "7489932bad2a524d9c80d69fe2955266f66765d5bfa483a4134a02d956c9aff7",
    "panvk_kbase_dvfs.c": "8704b6794311bd8b63fe94de50bb27c2d59f6fccb6807d199ade5568c3a6d59a",
    "panvk_kbase_dvfs.h": "a662420ebe84c42750ca698f6b7e4fff980f1097e832485000c9dcc291eaf9af",
    "panvk_kbase_powerd.c": "5d8e762968359cfe65fb6b35ea08ed849b6264900f111ca69af3af0d83bf66b9",
}
BLOCK = """if panfrost_kmds.contains('kbase')
  panvk_kbase_powerd = executable(
    'panvk-kbase-powerd',
    files('panvk_kbase_powerd.c'),
    install : true,
    install_dir : get_option('libdir'),
  )
endif"""
def isolate(d):
    for name, digest in PINS.items():
        f = d / name
        if f.is_symlink() or sha256(f.read_bytes()).hexdigest() != digest:
            raise ValueError("unreviewed input: " + name)
    meson = (d / "meson.build").read_text()
    if meson.count(BLOCK) != 1:
        raise ValueError("unexpected powerd build target")
    (d / "meson.build").write_text(meson.replace(BLOCK, "# Rodin: no power arbiter target."))
    (d / "panvk_kbase_dvfs.c").write_bytes(Path(__file__).with_name("dvfs-noop.c").read_bytes())
    (d / "panvk_kbase_powerd.c").unlink()
if __name__ == "__main__":
    isolate(Path(sys.argv[1]))
