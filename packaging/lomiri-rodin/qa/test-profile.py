#!/usr/bin/env python3
"""Verify the isolated Rodin profile through Lomiri's actual DeviceConfig and DisplayCutoutsModel."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from importlib.util import spec_from_file_location, module_from_spec
spec = spec_from_file_location("rodin_profile", Path(__file__).resolve().parents[1] / "profile.py")
profile = module_from_spec(spec)
spec.loader.exec_module(profile)
probe = str(Path(sys.argv.pop(1)).resolve())
panel = Path(sys.argv.pop(1)).resolve()
PANEL = json.loads(panel.read_bytes())
OBS = {"scope": "lomiri-private", "board": "xiaomi,rodin",
       "outputs": [{"name": "DSI-1", "index": 0, "primary": True, "mode_px": [1220, 2712],
                    "qml_size": [1220, 2712], "qml_dpr": 1, "orientation": "portrait"}]}


class Profile(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.obs = self.root / "observation.json"
        self.obs.write_text(json.dumps(OBS))
        self.dest = self.root / "profile"
        self.dest.mkdir()

    def model(self, override=None):
        env = {**os.environ, **json.loads((self.dest / "profile-env.json").read_bytes())}
        if override: env.update(override)
        proc = subprocess.run([probe], env=env, check=True, capture_output=True, text=True, timeout=5)
        return json.loads(proc.stdout.splitlines()[-1])

    def test_real_models_read_profile(self):
        profile.stage(panel, self.obs, self.dest)
        r = self.model()
        self.assertEqual((r["name"], r["category"], r["gu"], r["height"]), ("rodin", "phone", 25, 102))
        expected = [[571, 0, 78, 102]]
        for state in ("collapsed", "light", "expanded"): self.assertEqual(r[state], expected)
        self.assertEqual((r["landscape"], r["disabled"]), ([], []))
        self.assertEqual((r["orientation"], r["supported"]), (1, 1))  # Qt::PortraitOrientation
        self.assertFalse(json.loads((self.dest / "receipt.json").read_bytes())["physical_identity_verified_by_tool"])

    def test_other_device_never_inherits(self):
        profile.stage(panel, self.obs, self.dest)
        # libdeviceinfo selects by detected name. Never export the Rodin override system-wide.
        r = self.model({"DEVICEINFO_DEVICE_NAME": "generic-other"})
        self.assertNotEqual(r["name"], "rodin")
        self.assertEqual(r["collapsed"], [])

    def test_reject_wrong_coordinate_space_and_output(self):
        for key, value in [("name", "HDMI-A-1"), ("name", "Virtual-1"), ("index", 1), ("primary", False),
                           ("qml_size", [390, 868]), ("qml_dpr", 3.125), ("mode_px", [1080, 2400]),
                           ("orientation", "landscape")]:
            with self.subTest(key=key, value=value):
                negative = copy.deepcopy(OBS)
                negative["outputs"][0][key] = value
                with self.assertRaises(ValueError): profile.device_yaml(PANEL, negative)
        multiple = copy.deepcopy(OBS)
        multiple["outputs"].append(multiple["outputs"][0])
        with self.assertRaises(ValueError): profile.device_yaml(PANEL, multiple)

    def test_different_board_or_schema(self):
        for data in [dict(PANEL, board="generic"), dict(PANEL, cutout_envelope_xyxy_px=[0, 0, 0, 0])]:
            with self.assertRaises(ValueError): profile.device_yaml(data, OBS)
        with self.assertRaises(ValueError): profile.device_yaml(PANEL, dict(OBS, board="generic"))

    def test_never_replaces_profile(self):
        sentinel = self.dest / "keep"
        sentinel.write_text("original")
        with self.assertRaises(ValueError): profile.stage(panel, self.obs, self.dest)
        self.assertEqual(sentinel.read_text(), "original")


unittest.main()
