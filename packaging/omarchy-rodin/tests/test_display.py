"""No host/phone sysfs, compositor, or LED access. Exercise prepared readers."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

P = Path(__file__).resolve().parents[1]
UP = os.environ.get("RODIN_OMARCHY_UPSTREAM")

@unittest.skipUnless(UP, "provide the pinned donor")
class Display(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.stage=Path(tmp.name)/"profile"
        subprocess.run([sys.executable,P/"prepare.py",UP,self.stage],check=True)
        self.mobile=self.stage/"overlay/mobile"

    def test_only_compositor_dimensions_come_from_displayinfo(self):
        spec=importlib.util.spec_from_file_location("profile_display",self.mobile/"display.py")
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        monitor={"name":"HEADLESS-1","width":390,"height":868,"scale":1,"refreshRate":60}
        def read(args,**kwargs):
            self.assertEqual(args,["hyprctl","-j","monitors"])
            return json.dumps([None,monitor])
        with patch.dict(os.environ,{"HYPRLAND_INSTANCE_SIGNATURE":"fixture"}),patch.object(mod.subprocess,"check_output",side_effect=read),patch("builtins.open",side_effect=AssertionError("unexpected read")),patch.object(Path,"iterdir",side_effect=AssertionError("backlight scan")):
            result=mod.snapshot()
        self.assertNotIn("brightness",result);self.assertNotIn("backlight",result)
        self.assertEqual(result["monitors"],[{"name":"HEADLESS-1","width":390,"height":868,"scale":1,"refresh":60}])
        display=(self.mobile/"kit/DisplayPage.qml").read_text()
        self.assertNotIn("screen.brightness",display)
        self.assertNotIn('page.setAlwaysOn',display)
        self.assertNotIn('page.setPowerCamera',display)
        self.assertIn('MobileTheme.ledPercent >= 0',display)
        self.assertIn('MobileTheme.settingsWantLight = visible',display)

    @unittest.skipUnless(shutil.which("node"),"run Node for event interleavings")
    def test_canonical_reader_open_close_and_stale_event(self):
        subprocess.run(["node",P/"tests/display-epoch.cjs",self.mobile],check=True,timeout=5)
