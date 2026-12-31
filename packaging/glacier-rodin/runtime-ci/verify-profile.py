#!/usr/bin/env python3
"""Use the #148 source profile's exact six patch hashes and order."""
import hashlib
from pathlib import Path
import sys
root = Path(sys.argv[1]).resolve()
pins = dict(line.strip().split(None, 1)[::-1] for line in
            (root / "packaging/glacier-source-profile/SOURCE-SHA256SUMS").read_text().splitlines())
p = root / "packaging/glacier-rodin"
ordered = [
    ("01-host-status", "host-status/glacier-2.1-rodin-host-status.patch"),
    ("02-panel", "glacier-2.1-rodin-panel.patch"),
    ("03-cards", "glacier-2.1-rodin-cards.patch"),
    ("04-launcher", "launcher/glacier-2.1-rodin-first-run.patch"),
    ("05-ui-profile", "glacier-2.1-rodin-ui-profile.patch"),
    ("06-safe-close", "glacier-2.1-rodin-safe-close.patch"),
]
for tag, path in ordered:
    full = p / path
    if hashlib.sha256(full.read_bytes()).hexdigest() != pins[f"patches/{tag}.patch"]:
        raise ValueError(f"source-profile patch mismatch {path}")
    print(full)
