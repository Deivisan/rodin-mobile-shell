#!/usr/bin/env python3
"""Relocate only real qmake-generated metadata, reject unexpected prefix paths."""
import sys
from pathlib import Path
src, out, sysroot = sys.argv[1:]
text = Path(src).read_text()
for old, new in [
    (f"prefix={sysroot}/usr", "prefix=/opt/lomiri-rodin"),
    ("libdir=/usr/lib", "libdir=${prefix}/lib"),
    ("includedir=/usr/include/qt", "includedir=${prefix}/include/qt"),
]:
    lines = text.splitlines()
    if lines.count(old) != 1:
        raise ValueError(f"unexpected upstream .pc: {old}")
    text = text.replace(old+"\n", new+"\n", 1)
if sysroot in text or "Version: 5.15.19\n" not in text or "Requires: Qt5Core\n" not in text:
    raise ValueError("metadata does not match upstream QtSensors")
Path(out).write_text(text)
