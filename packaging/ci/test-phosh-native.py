#!/usr/bin/env python3
"""Metadata/ownership negatives, never confuse synthetic archive with ARM ELF."""
import contextlib
import importlib.util
import io
from pathlib import Path
import tarfile
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("check_native", Path(__file__).with_name("check-phosh-native.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def pkg(path, name, version, paths, depends, provides=()):
    info = [f"pkgname = {name}", f"pkgver = {version}", "arch = aarch64"]
    info += [f"depend = {val}" for val in depends]
    info += [f"provides = {val}" for val in provides]
    with tarfile.open(path, "w") as tar:
        for filename, raw in [(".PKGINFO", ("\n".join(info)+"\n").encode()),
                              *((x, b"fixture only") for x in sorted(paths))]:
            entry = tarfile.TarInfo(filename)
            entry.size = len(raw)
            tar.addfile(entry, io.BytesIO(raw))


class Gates(unittest.TestCase):
    def check_pair(self, npaths=None, ppaths=None, deps=None, pdeps=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            n, p = root / "native.tar", root / "profile.tar"
            pkg(n, "phosh-rodin-native", "0.59.0-1",
                m.RUNTIME | {m.PAM} if npaths is None else npaths,
                ("mesa-kbase-provider", "rodin-libglvnd") if deps is None else deps,
                ("phosh=0.59.0", "phoc=0.59.0", "stevia=0.59.0", "phosh-osk-provider"))
            pkg(p, "phosh-rodin-profile", "0.1.0-2",
                m.PROFILE if ppaths is None else ppaths,
                ("phosh-rodin-native=0.59.0", "rodin-host-capabilities>=0.1.0") if pdeps is None else pdeps)
            with contextlib.redirect_stdout(io.StringIO()):
                m.archives(n, p)

    def test_correct_ownership_metadata(self):
        self.check_pair()

    def test_fake_provider_without_binaries_rejected(self):
        with self.assertRaisesRegex(ValueError, "incomplete"):
            self.check_pair(npaths={m.PAM})

    def test_duplicate_common_owner_rejected(self):
        with self.assertRaisesRegex(ValueError, "common owner"):
            self.check_pair(ppaths=m.PROFILE | {m.COMMON+"export.py"})

    def test_duplicate_profile_owner_rejected(self):
        with self.assertRaisesRegex(ValueError, "overlap"):
            self.check_pair(npaths=m.RUNTIME | {m.PAM} | m.PROFILE)

    def test_stock_direct_provider_rejected(self):
        with self.assertRaisesRegex(ValueError, "stock GPU"):
            self.check_pair(deps=("mesa-kbase-provider", "rodin-libglvnd", "mesa"))

    def test_profile_missing_runtime_dep_rejected(self):
        with self.assertRaisesRegex(ValueError, "direct dependencies"):
            self.check_pair(pdeps=("rodin-host-capabilities>=0.1.0",))

    def test_stage_rejects_non_distro_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in m.RUNTIME | {m.PAM}:
                p = root/name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("fixture")
            with self.assertRaisesRegex(ValueError, "PAM differs"):
                m.stage(root)

if __name__ == "__main__":
    unittest.main(verbosity=2)
