#!/usr/bin/env python3
"""Check both staging modes with a private filesystem; no host/pacman changes."""
import hashlib
import runpy
from pathlib import Path
import subprocess
import tempfile
import unittest

P=Path(__file__).resolve().parents[1]
SHARED="usr/share/rodin-host-capabilities"
PIN=runpy.run_path(str(P/"bin/panel-probe.py"))["CHECKSUMS"]


def stage(root, mode=None):
    args=[P/"stage.sh"]+([mode] if mode else [])+[root]
    return subprocess.run(args,capture_output=True,check=True)


class Ownership(unittest.TestCase):
    def test_default_and_explicit_alpm_omit_shared_payload(self):
        with tempfile.TemporaryDirectory() as d:
            for mode,path in ((None,"default"),("--alpm","alpm")):
                root=Path(d)/path;stage(root,mode)
                self.assertFalse((root/SHARED).exists())
                self.assertTrue((root/"usr/lib/phosh-rodin/panel-probe.py").is_file())
                self.assertTrue((root/"usr/share/phosh-rodin/defaults").is_file())

    def test_legacy_explicit_and_conflict_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            stage(root,"--bundle-legacy");stage(root,"--bundle-legacy")
            for n,sha in PIN.items():
                self.assertEqual(hashlib.sha256((root/SHARED/n).read_bytes()).hexdigest(),sha)
            foreign=root/SHARED/"export.py"
            foreign.write_bytes(b"existing shared owner")
            # --alpm doesn't touch the shared owner, regardless of its contents.
            stage(root,"--alpm")
            self.assertEqual(foreign.read_bytes(),b"existing shared owner")
            p=subprocess.run([P/"stage.sh","--bundle-legacy",root],capture_output=True)
            self.assertNotEqual(p.returncode,0)
            self.assertEqual(foreign.read_bytes(),b"existing shared owner")
            # Simulated removal of only profile-owned paths leaves shared owner intact.
            for own in ("usr/lib/phosh-rodin/session","usr/lib/phosh-rodin/places.py",
                        "usr/lib/phosh-rodin/panel-probe.py","usr/lib/phosh-rodin/setup.py",
                        "usr/share/wayland-sessions/phosh-rodin.desktop"):
                (root/own).unlink()
            self.assertEqual(foreign.read_bytes(),b"existing shared owner")


if __name__=="__main__":unittest.main()
