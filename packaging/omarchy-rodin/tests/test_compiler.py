"""Offline parser gate for a hash-pinned tree. Qt/checkout are opt-in, no downloads."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
UPSTREAM = os.environ.get("RODIN_OMARCHY_UPSTREAM")


@unittest.skipUnless(UPSTREAM, "set RODIN_OMARCHY_UPSTREAM to test the pinned overlay")
class ProfileBytecode(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name) / "profile"
        subprocess.run([sys.executable, HERE / "prepare.py", UPSTREAM, self.out], check=True)

    def test_mismatched_input_rejected_before_compile(self):
        with (self.out / "overlay/mobile/shell.qml").open("ab") as handle:
            handle.write(b"// changed profile\n")
        run = subprocess.run([sys.executable, HERE / "check-qml.py", self.out, "--compiler",
                              "/no/compiler/must/run"], capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("Input does not match", run.stderr)

    @unittest.skipUnless(os.environ.get("RODIN_QMLCACHEGEN"), "set RODIN_QMLCACHEGEN for real Qt 6")
    def test_compile_with_real_qt_and_no_runtime_claim(self):
        output = subprocess.check_output([sys.executable, HERE / "check-qml.py", self.out], text=True)
        receipt = json.loads(output)
        designated = json.loads((HERE / "sources.json").read_text())["files"]
        self.assertEqual(receipt["qml_files"], sorted(p for p in designated if p.endswith(".qml")))
        self.assertEqual(receipt["scope"], "offline/host")
        self.assertIn("Hyprland session", receipt["not_tested"])
        self.assertIn("DSI", receipt["not_tested"])
        self.assertFalse(list(self.out.rglob("*.qmlc")))
