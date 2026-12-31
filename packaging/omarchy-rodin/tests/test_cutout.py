import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
UPSTREAM = os.environ.get("RODIN_OMARCHY_UPSTREAM")


@unittest.skipUnless(UPSTREAM and shutil.which("node"), "set RODIN_OMARCHY_UPSTREAM and install Node")
class Cutout(unittest.TestCase):
    def test_receipts_at_prepared_entry_point(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "profile"
            subprocess.run([sys.executable, HERE / "prepare.py", UPSTREAM, out], check=True)
            subprocess.run(["node", HERE / "tests/cutout-handlers.cjs", out], check=True, timeout=5)
