#!/usr/bin/env python3
"""Compile the actual .27 Mutter split functions against small in-memory objects.

Usage: python3 probe-mutter-split.py MUTTER-CHECKOUT [--baseline]
Doesn't run a compositor, connect to a display or install an executable.
"""
import argparse
import pathlib
import re
import subprocess
import tempfile

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("source", type=pathlib.Path)
p.add_argument("--baseline", action="store_true")
args = p.parse_args()
units = {
    "core/window.c": [
        "meta_window_find_tile_match", "meta_window_get_tile_fraction_with_mode",
        "meta_window_get_tile_area", "meta_window_update_tile_fraction"],
    "compositor/meta-window-drag.c": ["adjust_size_for_tile_match"],
    "compositor/edge-resistance.c": ["apply_edge_resistance_to_each_side"],
}
with tempfile.TemporaryDirectory() as tmp:
    out = pathlib.Path(tmp)
    sections = []
    for path, names in units.items():
        source = (args.source / "src" / path).read_text()
        for name in names:
            # At the pin, function definitions use GNU style (body ends at ^}).
            definition = re.search(r'^(?:static (?:void|gboolean|MetaWindow \*)|void)\n'
                                   + name + r' \([^{};]*?\)\n\{.*?^\}', source, re.M | re.S)
            if not definition:
                raise ValueError(f"cannot isolate {path}: {name}")
            sections.append(definition[0])
    (out / "mutter-under-test.inc").write_text("\n".join(sections))
    flags = ["-std=c11", "-Wall", "-Werror", "-Wno-unused-variable","-Wno-unused-but-set-variable",
             "-Wno-unused-function", "-Wno-sign-compare", "-O1", "-fsanitize=undefined"]
    if args.baseline:
        flags += ["-DBASELINE"]
    executable = out / "probe"
    subprocess.run(["cc", *flags, "-I", str(out), str(pathlib.Path(__file__).with_name("mutter-split-fixture.c")),
                    "-lm", "-o", str(executable)], check=True)
    subprocess.run([executable], check=True)
