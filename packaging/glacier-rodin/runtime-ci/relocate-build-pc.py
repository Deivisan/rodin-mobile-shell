#!/usr/bin/env python3
"""Rewrite only the source-built Lipstick .pc inside DESTDIR for dependency resolution."""
from pathlib import Path
import sys
p, prefix = Path(sys.argv[1]), Path(sys.argv[2]).resolve()
text = p.read_text()
expected = {
    'prefix="/usr"': f'prefix="{prefix}/usr"',
    'libdir=${prefix}/lib': 'libdir=${prefix}/lib64',
    'Libs: -llipstick-qt6': 'Libs: -L${libdir} -llipstick-qt6',
}
for old, new in expected.items():
    if text.splitlines().count(old) != 1:
        raise ValueError(f"upstream lipstick.pc changed: {old}")
    text = text.replace(old + "\n", new + "\n", 1)
p.write_text(text)
