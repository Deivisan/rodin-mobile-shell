#!/usr/bin/env python3
"""Run the compiled Glacier model in per-test private XDG trees, with real GIO desktop entry handling."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

probe = str(Path(sys.argv.pop(1)).resolve())
FIRE, CODE, TG, VLC = "firefox.desktop", "ai.opencode.desktop.dev.desktop", "org.telegram.desktop.desktop", "vlc.desktop"
CHROME, BIRD = "google-chrome.desktop", "org.ladybird.Ladybird.desktop"
ALL = [FIRE, CODE, TG, VLC, CHROME, BIRD]


class Seed(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="rodin-first-launch-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.config = self.root / "config"
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.desktop_data = self.root / "system" / "applications"
        self.user_data = self.root / "private" / "applications"
        self.desktop_data.mkdir(parents=True)
        self.user_data.mkdir(parents=True)
        self.saved = self.config / "glacier-home" / "homescreen.json"
        self.e = {**os.environ, "GLACIER_RODIN_DAILY_APPS": "1", "XDG_CONFIG_HOME": str(self.config),
                  "XDG_CURRENT_DESKTOP": "Glacier", "XDG_DATA_HOME": str(self.root / "private"),
                  "XDG_DATA_DIRS": str(self.root / "system"), "HOME": str(self.root),
                  "PATH": str(self.bin), "GIO_USE_VFS": "local"}
        for name in ["test-app", "other-app"]:
            out = self.bin / name
            out.write_text("#!/bin/sh\nprintf 'unexpected launch' > \"$HOME/launched\"\n")
            out.chmod(0o755)

    def desktop(self, app, *, extra="", user=False, command="test-app %U"):
        path = self.user_data if user else self.desktop_data
        (path / app).write_text("[Desktop Entry]\nType=Application\nName=Test app\nExec=" + command + "\n" + extra)

    def snapshot(self):
        result = subprocess.run([probe], env=self.e, check=True, text=True, capture_output=True, timeout=5)
        self.assertFalse((self.root / "launched").exists())
        return json.loads(result.stdout)

    def test_six_valid_primary_and_secondary(self):
        for app in ALL: self.desktop(app)
        self.desktop("glacier-camera.desktop")
        r = self.snapshot()
        self.assertEqual(r["dock"], ALL[:4])
        self.assertEqual([(i["desktopFile"], i["gridX"], i["gridY"]) for i in r["desktop"]], [(CHROME, 0, 0), (BIRD, 1, 0)])
        self.assertEqual(len(json.loads(self.saved.read_bytes())), 6)

    def test_absent_hidden_nodisplay_tryexec_and_missing_exec(self):
        self.desktop(FIRE)
        self.desktop(FIRE, extra="Hidden=true\n", user=True)
        self.desktop(TG, extra="NoDisplay=true\n")
        self.desktop(CODE, extra="TryExec=not-installed\n")
        self.desktop(VLC, command="missing-binary %U")
        self.desktop(CHROME, extra="OnlyShowIn=KDE;GNOME;\n")
        self.desktop("org.unrequested.Phone.desktop")
        self.assertEqual(self.snapshot(), {"dock": [], "desktop": []})
        self.assertFalse(self.saved.exists())
        self.desktop(BIRD)
        self.assertEqual([i["desktopFile"] for i in self.snapshot()["desktop"]], [BIRD])

    def test_alias_name_or_telegram_impostor_does_not_match(self):
        self.desktop("not-telegram.desktop")
        self.desktop(TG + ".disabled")
        self.assertEqual(self.snapshot(), {"dock": [], "desktop": []})

    def test_keep_existing_empty_malformed_or_custom_bytes(self):
        self.desktop(VLC)
        self.saved.parent.mkdir(parents=True)
        for contents in [b"[]\n", b"{bad JSON", b'[{"desktopFile":"own.desktop","location":"dock"}]']:
            self.saved.write_bytes(contents)
            r = self.snapshot()
            self.assertEqual(self.saved.read_bytes(), contents)
            self.assertNotIn(VLC, r["dock"])

    def test_existing_profile_link_is_preserved(self):
        self.desktop(VLC)
        self.saved.parent.mkdir(parents=True)
        target = self.root / "separate-profile"
        self.saved.symlink_to(target)
        self.assertEqual(self.snapshot(), {"dock": [], "desktop": []})
        self.assertFalse(target.exists())

    def test_second_launch_does_not_overwrite(self):
        self.desktop(VLC)
        self.assertEqual(self.snapshot()["dock"], [VLC])
        before = self.saved.read_bytes()
        self.desktop(FIRE)
        self.assertEqual(self.snapshot()["dock"], [VLC])
        self.assertEqual(self.saved.read_bytes(), before)

    def test_plain_upstream_profile_still_uses_nemo_defaults(self):
        del self.e["GLACIER_RODIN_DAILY_APPS"]
        self.assertEqual(self.snapshot()["dock"], ["glacier-dialer.desktop", "glacier-messages.desktop",
                                                   "glacier-browser.desktop", "glacier-camera.desktop"])


unittest.main()
