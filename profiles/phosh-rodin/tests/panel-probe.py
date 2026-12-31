#!/usr/bin/env python3
"""Canonical exporter fixture integration (never a physical capture)."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CONTRACT = Path(sys.argv.pop(1)).resolve()
PROFILE = Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("panel_probe",PROFILE/"bin/panel-probe.py")
probe=importlib.util.module_from_spec(spec);spec.loader.exec_module(probe)
sys.path.insert(0,str(CONTRACT))
import test_export

class Tests(unittest.TestCase):
    def setUp(self):
        self.fixture=test_export.TestExport()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root=self.fixture.root
        self.fixture.put("sys/class/drm/card0-DSI-1/status","connected")
        self.fixture.put("sys/class/drm/card0-DSI-1/modes","1220x2712\n")
    def test_native_generic_dt_with_exact_attestations(self):
        self.assertTrue(probe.identify(CONTRACT,self.root))
    def test_soc_alone_other_cohort_virtual_and_ambiguous(self):
        f=self.fixture
        for key, value in [
            ("run/rodin-boot-tag","wrong"),
            ("proc/sys/kernel/osrelease","other"),
            ("sys/class/drm/card0-DSI-1/status","disconnected"),
            ("sys/class/drm/card0-DSI-1/modes","1080x2400"),
            ("proc/sys/kernel/random/boot_id","invalid")]:
            old=(self.root/key).read_text();f.put(key,value)
            self.assertFalse(probe.identify(CONTRACT,self.root),key);f.put(key,old)
        f.put("sys/class/drm/card1-DSI-1/status","connected")
        self.assertFalse(probe.identify(CONTRACT,self.root))
        f.put("sys/class/drm/card1-DSI-1/status","disconnected")
        (self.root/"etc/rodin-persist-marker").unlink()
        self.assertFalse(probe.identify(CONTRACT,self.root))
    def test_no_contract_or_changed_provider(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp)
            self.assertFalse(probe.identify(base,self.root))
            for name in probe.CHECKSUMS:
                (base/name).write_bytes((CONTRACT/name).read_bytes())
            (base/"presentation.py").write_text("raise RuntimeError('must not execute')")
            self.assertFalse(probe.identify(base,self.root))
    def test_actual_cli_refuses_fixture_path(self):
        p=subprocess.run([sys.executable,"-I","-B",PROFILE/"bin/panel-probe.py",self.root],
                         capture_output=True,text=True,timeout=3)
        self.assertEqual(p.returncode,3);self.assertFalse(p.stdout)
if __name__=="__main__":unittest.main()
