import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

P = Path(__file__).resolve().parents[1]
render = runpy.run_path(str(P / "prepare.py"))["render_catalog"]
UPSTREAM = os.environ.get("RODIN_OMARCHY_UPSTREAM")


class EntryIDs(unittest.TestCase):
    def test_exactly_one_suffix_and_no_case_folding(self):
        self.assertEqual(render("g=/* RODIN_DAILY_IDS */ []", [["org.telegram.desktop.desktop", "org.App.desktop"]]),
                         'g=[["org.telegram.desktop","org.App"]]')
    def test_invalid_or_duplicated_identity_is_not_silently_accepted(self):
        for bad in ([], [[]], [["vlc"]], [["../vlc.desktop"]], [["a.desktop"], ["a.desktop"]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                render("/* RODIN_DAILY_IDS */ []", bad)

    @unittest.skipUnless(UPSTREAM and shutil.which("node"), "set RODIN_OMARCHY_UPSTREAM and install Node")
    def test_prepared_drawer_search_and_home_use_identical_ids(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "profile"
            subprocess.run([sys.executable, P / "prepare.py", UPSTREAM, out], check=True)
            subprocess.run(["node", P / "tests/catalog-handlers.cjs", out], check=True, timeout=5)
