"""Check the assembled Network screen and exercise its JS routes, without nmcli/DBus."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

P = Path(__file__).resolve().parents[1]
UPSTREAM = os.environ.get("RODIN_OMARCHY_UPSTREAM")


@unittest.skipUnless(UPSTREAM, "set RODIN_OMARCHY_UPSTREAM to test the pinned overlay")
class NetworkBoundaries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        out = Path(cls.tmp.name) / "prepared"
        subprocess.run([sys.executable, P / "prepare.py", UPSTREAM, out], check=True)
        cls.mobile = out / "overlay/mobile"

    def test_no_hidden_hotspot_vpn_or_data_probe(self):
        a = (self.mobile / "settings/shell.qml").read_text()
        b = (self.mobile / "NotificationShade.qml").read_text()
        for path in ("omarchy-mobile-vpn", "omarchy-mobile-hotspot", "omarchy-mobile-data"):
            self.assertNotIn(path, a + b)
        self.assertNotIn("DataUsagePage {", a)  # Would probe NM even if hidden!
        self.assertNotIn("readable by the system only", a)
        for label in ("Modem não validado", "Modo AP não validado", "Cofre não validado"):
            self.assertIn(label, a)
        self.assertIn('label: "Wi-Fi radio"', a)
        self.assertIn('onClicked: shade.networkAction("radio"', b)

    @unittest.skipUnless(shutil.which("node"), "Node is needed for QML controller replay")
    def test_replay_actual_settings_and_shade_handlers(self):
        subprocess.run(["node", P / "tests/network-handlers.cjs", self.mobile], check=True, timeout=5)
