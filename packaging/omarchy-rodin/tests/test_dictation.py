"""Exercise the *assembled* pinned helper, not a mock of its locale policy.

Set RODIN_OMARCHY_UPSTREAM to an unmodified checkout of sources.json's revision.
No audio, download, model, mic, user configuration or hardware is required.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

PROFILE = Path(__file__).resolve().parents[1]
UPSTREAM = os.environ.get("RODIN_OMARCHY_UPSTREAM")


@unittest.skipUnless(UPSTREAM, "set RODIN_OMARCHY_UPSTREAM to test the pinned overlay")
class DictationLocale(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stage = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.stage.cleanup)
        cls.out = Path(cls.stage.name) / "profile"
        subprocess.run([sys.executable, PROFILE / "prepare.py", UPSTREAM, cls.out], check=True)
        cls.helper = cls.out / "overlay/mobile/dictate.py"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)

    def run_helper(self, *args, **locale):
        # The child has no ambient credentials, commands or PipeWire socket.
        # A fake venv interpreter is a trip wire for an accidental exec.
        venv_python = self.home / "data/omarchy-mobile/dictation/venv/bin/python3"
        venv_python.parent.mkdir(parents=True, exist_ok=True)
        venv_python.write_text('#!/bin/sh\n: > "$HOME/unexpected-engine"\nexit 77\n')
        venv_python.chmod(0o755)
        config = self.home / "config"
        env = {"HOME": str(self.home), "PATH": "", "PYTHONCOERCECLOCALE": "0",
               "XDG_DATA_HOME": str(self.home / "data"), "XDG_CONFIG_HOME": str(config), **locale}
        p = subprocess.run([sys.executable, self.helper, *args], env=env, capture_output=True,
                           encoding="utf-8", timeout=3)
        self.assertFalse((self.home / "unexpected-engine").exists(), p.stderr)
        self.assertFalse(config.exists(), p.stderr)
        return p.returncode, json.loads(p.stdout)

    def test_portuguese_refuses_capture_and_english_models_before_exec(self):
        for args in (("listen",), ("listen", "--file", "/not-opened.wav"), ("install", "tiny"),
                     ("fetch", "small"), ("use", "tiny")):
            with self.subTest(args=args):
                rc, state = self.run_helper(*args, LANG="pt_BR.UTF-8")
                self.assertEqual(rc, 1)
                self.assertIs(state["available"], False)
                self.assertIn("português", state["error"])
                self.assertNotIn("setup", state)  # do not redirect to a download

    def test_portuguese_status_does_not_advertise_english_models(self):
        for env in ({"LANG": "pt"}, {"LANG": "pt-BR"}, {"LANG": "en_US", "LC_MESSAGES": "pt_BR"},
                    {"LANG": "en", "LC_MESSAGES": "en_US", "LC_ALL": "PT_br.UTF-8"}):
            with self.subTest(env=env):
                rc, state = self.run_helper("status", **env)
                self.assertEqual(rc, 0)
                self.assertIs(state["available"], False)
                self.assertEqual(state["models"], {})
                self.assertIsNone(state["model"])

    def test_english_status_and_locale_precedence_preserved(self):
        for env in ({"LANG": "en_US.UTF-8"}, {"LANG": "pt_BR", "LC_MESSAGES": "en_US"},
                    {"LANG": "pt_BR", "LC_MESSAGES": "pt_BR", "LC_ALL": "C"}):
            with self.subTest(env=env):
                rc, state = self.run_helper("status", **env)
                self.assertEqual(rc, 0)
                self.assertEqual(set(state["models"]), {"small", "tiny"})

    def test_view_routes_use_the_same_guard_and_leave_typing_available(self):
        # Wiring check only, not a Quickshell/hardware screenshot or a touch test.
        mobile = self.out / "overlay/mobile"
        keyboard = (mobile / "keyboard/shell.qml").read_text()
        self.assertIn("MobileTheme.portugueseSpeech ? 0 : 56", keyboard)
        self.assertIn("if (MobileTheme.portugueseSpeech || dictation.running) return;", keyboard)
        self.assertIn("if (root.micW > 0 &&", keyboard)
        self.assertIn("MobileTheme.portugueseSpeech", (mobile / "kit/KeyboardPage.qml").read_text())
        wisp = (mobile / "apps/wisp/shell.qml").read_text()
        self.assertIn("enabled: stops || typed || !MobileTheme.portugueseSpeech", wisp)
        self.assertIn("Português (Brasil) indisponível", (mobile / "kit/KeyboardPage.qml").read_text())


if __name__ == "__main__":
    unittest.main()
