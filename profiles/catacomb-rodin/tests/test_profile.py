import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import runpy

ROOT = Path(__file__).resolve().parents[1]
MODULE = runpy.run_path(str(ROOT / "catacomb-rodin"))
CMD = MODULE["IPC"]


class Profile(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.stage = Path(self.tmp.name) / "stage"
        subprocess.run(["make", "-s", "stage", f"DESTDIR={self.stage}"], cwd=ROOT, check=True)
        self.bin = self.stage / "usr/bin/catacomb-rodin"
        self.share = self.stage / "usr/share/rodin/catacomb"
        self.env = {**os.environ, "HOME": self.tmp.name, "XDG_CONFIG_HOME": self.tmp.name,
                    "XDG_RUNTIME_DIR": self.tmp.name}
        self.env.pop("WAYLAND_DISPLAY", None)
        self.env.pop("DISPLAY", None)
        self.env.pop("RODIN_CATACOMB_PROFILE", None)

    def launch(self, *args, extra=None):
        return subprocess.run([str(self.bin), *args], env={**self.env, **(extra or {})},
                              text=True, capture_output=True)

    def test_staged_plan_uses_upstream_units(self):
        p = self.launch("plan")
        self.assertEqual(p.returncode, 0, p.stderr)
        plan = json.loads(p.stdout); g = plan["geometry"]
        self.assertEqual(plan["physical"], "NOT_TESTED")
        self.assertEqual(g["logical"], [round(n / g["scale"]) for n in g["physical"]])
        # Smithay 1/120 and Deadzone::transform(round) must still cover all physical rows.
        self.assertEqual(g["scale"] * 120, 375)
        rows = math.floor(g["android_envelope_px"][3]/g["scale"] + 0.5)
        self.assertEqual(rows, g["global_top_logical"])
        self.assertGreaterEqual(rows * g["scale"], g["android_envelope_px"][3])
        self.assertIn(["deadzone","global","--orientation","portrait","--top","102"], CMD)
        self.assertFalse(any(c[:2] == ["deadzone", "fullscreen"] for c in CMD))
        self.assertEqual((rows, g["handle_logical"], g["status_logical"]), (33, 16, 48))

    def test_drm_identity_not_resolution_or_vkms(self):
        drm = Path(self.tmp.name) / "drm"; drm.mkdir()
        def add(name, state, mode):
            p=drm/name; p.mkdir(exist_ok=True)
            (p/"status").write_text(state+"\n"); (p/"modes").write_text(mode+"\n")
        f=MODULE["check_seat_outputs"]
        add("card0-Virtual-1", "connected", "1220x2712")
        with self.assertRaisesRegex(ValueError,"not DSI"): f(drm)
        add("card1-DSI-1","connected","1220x2712")
        with self.assertRaisesRegex(ValueError,"one connected"): f(drm)
        add("card0-Virtual-1","disconnected","1220x2712")
        self.assertEqual(f(drm),"card1-DSI-1")
        add("card1-DSI-1","connected","1080x2400")
        with self.assertRaisesRegex(ValueError,"portrait mode"): f(drm)

    def test_panel_matches_geometry_and_does_not_claim_radios(self):
        p = json.loads((self.share / "panel/config.json").read_text())
        self.assertEqual(p["height"], MODULE["geometry"]()["status_logical"])
        self.assertEqual(p["modules-center"], [])
        self.assertEqual(set(p["modules-left"] + p["modules-right"]), {"clock", "custom/rodin-status", "custom/apps"})
        self.assertEqual(p["custom/apps"]["on-click"], "tzompantli")

    def test_no_blind_session_or_init(self):
        for cmd, extra in [("session", {}),("session", {"WAYLAND_DISPLAY":"wayland-1"}),
                           ("init",{}), ("init", {"RODIN_CATACOMB_PROFILE":"1","WAYLAND_DISPLAY":"../other"})]:
            p = self.launch(cmd, extra=extra)
            self.assertNotEqual(p.returncode, 0)
        self.assertFalse((Path(self.tmp.name) / "catacomb").exists())
        self.assertFalse((self.stage / "usr/share/wayland-sessions").exists())

    def test_foreign_config_preserved(self):
        cfg = Path(self.tmp.name) / "catacomb"; cfg.mkdir()
        (cfg / "initrc").write_text("personal config\n")
        p = self.launch("session")
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual((cfg / "initrc").read_text(), "personal config\n")

    def test_no_global_gesture_or_power_overrides(self):
        self.assertEqual(CMD, [
            ["orientation","--lock","portrait"], ["scale","3.125"],
            ["deadzone","global","--orientation","portrait","--top","102"],
            ["gesture-handle","--height","16"], ["keyboard-config","--model","pc105","--layout","br"]])
        self.assertEqual((self.share / "initrc").read_text().splitlines()[-1], "exec catacomb-rodin init")

    def test_soft_ipc_error_is_still_failure(self):
        result = subprocess.CompletedProcess([], 0, "", "error: Permission denied")
        with mock.patch("subprocess.run", return_value=result):
            with self.assertRaisesRegex(ValueError, "Permission denied"):
                MODULE["run_ipc"](["scale"])
