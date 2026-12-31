#!/usr/bin/python3
"""Select the existing Rodin panel resource only with the canonical native identity."""
import hashlib
import json
from pathlib import Path
import sys
import types

BASE = Path("/usr/share/rodin-host-capabilities")
CHECKSUMS = {
    "export.py": "1ad3f68d180b365c28796bb40c7ef5748bf0e71dbe0b9dd3ac5cac083d61c815",
    "presentation.py": "612d6bdc1d4bbd9d80d9e6f4fad7282948a2aa1b243b5c6b06d166308558dd3c",
    "catalog.json": "87389a6f86eb02bcab1784ffd63c5168b6f0538f39d78811cdd31a17707aa756",
}
TOKEN = "rodin-native-panel-v1"


def producer(base):
    # Load pinned code bytes themselves, not an arbitrary module on PYTHONPATH
    # or a second read of the file. The system common contract is optional.
    data = {}
    for name, digest in CHECKSUMS.items():
        p = base / name
        with p.open("rb") as stream:
            content = stream.read(65537)
        if hashlib.sha256(content).hexdigest() != digest:
            raise ValueError("unrecognized contract")
        data[name] = content
    previous = sys.modules.get("presentation")
    try:
        modules = []
        for name in ("presentation", "export"):
            module = types.ModuleType(name)
            module.__file__ = str(base / (name + ".py"))
            if name == "presentation":
                sys.modules[name] = module
            exec(compile(data[name + ".py"], module.__file__, "exec"), module.__dict__)
            modules.append(module)
        return modules[1], json.loads(data["catalog.json"])
    finally:
        if previous is None:
            sys.modules.pop("presentation", None)
        else:
            sys.modules["presentation"] = previous


def identify(base, root):
    try:
        h, catalog = producer(base)
        target = catalog["target"]
        identity = h.native_identity(root, target)
        before = h.boot_epoch(root)
        if not identity or not before:
            return False
        # Exact DSI topology from the Rodin port; never resolve the generic SoC
        # to a panel on a virtual monitor, external display or ambiguous DSI.
        drm = root/"sys/class/drm"
        dsi = [p for p in drm.glob("card*-DSI-*/status") if h.read(p) == "connected"]
        if len(dsi) != 1 or dsi[0].parent.name != "card0-DSI-1":
            return False
        if "1220x2712" not in h.read(dsi[0].parent/"modes").splitlines():
            return False
        return h.boot_epoch(root) == before and h.native_identity(root, target) == identity
    except (OSError, ValueError, KeyError, TypeError):
        return False


if __name__ == "__main__":
    # No fixture path, environment selector or identity override on production CLI.
    if len(sys.argv) != 1 or not identify(BASE, Path("/")):
        sys.exit(3)
    print(TOKEN)
