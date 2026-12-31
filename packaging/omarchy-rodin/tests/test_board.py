"""Actual canonical producer on a synthetic root + prepared board consumer; no physical devices."""
import importlib.util
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

P = Path(__file__).resolve().parents[1]
UP = os.environ.get('RODIN_OMARCHY_UPSTREAM')
CONTRACT = os.environ.get('RODIN_HOST_CONTRACT') or str(P.parents[1]/'hardware/rodin')


@unittest.skipUnless(UP and (Path(CONTRACT)/'test_export.py').exists(),'requires pinned Omarchy + 4d75332 contract source')
class FullIdentity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        out=Path(cls.tmp.name)/'overlay'
        subprocess.run([sys.executable,P/'prepare.py',UP,out],check=True)
        cls.m = runpy.run_path(str(out/'overlay/mobile/about.py'))
        with patch.object(sys,'path',[CONTRACT,*sys.path]):
            cls.producer=runpy.run_path(str(Path(CONTRACT)/'test_export.py'))

    def setUp(self):
        self.f=self.producer['TestExport']()
        self.f.setUp(); self.addCleanup(self.f.doCleanups)
        self.clock=2040
        self.result=None

    def board(self):
        def run(cmd, **kwargs):
            self.assertEqual(cmd[-3:],['/usr/share/rodin-host-capabilities/export.py','--only','power.battery_level'])
            self.assertTrue(kwargs['check'])
            prod=self.producer['h']
            result=prod.sample(prod.read_json(prod.ROOT/'catalog.json'),self.f.root, clock=lambda:2000, only='power.battery_level')
            if self.result: self.result(result)
            return SimpleNamespace(stdout=json.dumps(result).encode())
        return self.m['native_board'](self.f.root/'proc',run,lambda:self.clock)

    def test_real_cohort_generic_dt_no_bms(self):
        self.f.put('sys/firmware/devicetree/base/compatible','mediatek,mt6899\0')
        self.f.put('sys/class/power_supply/bms/capacity','no sensor')
        self.assertTrue(self.board())
        opts=dict(proc=self.f.root/'proc',etc=self.f.root/'etc',state=self.f.root/'state',dt=self.f.root/'sys/firmware/devicetree/base',board_probe=lambda _:self.board())
        self.f.put('proc/cmdline','androidboot.slot_suffix=_a')
        self.assertEqual(self.m['main'](['board'],**opts),{'board':'xiaomi,rodin'})
        self.assertEqual(self.m['main']([],**opts)['slot'],'a')
        self.f.put('etc/rodin-persist-marker','foreign')
        self.assertEqual(self.m['main'](['board'],**opts),{'board':''})
        self.assertEqual(self.m['main']([],**opts)['slot'],'')

    def test_no_shortcut_for_soc_or_board_alias(self):
        orig=self.producer['FILES']
        for compatible in ('mediatek,mt6899\0','xiaomi,rodin\0mediatek,mt6899\0'):
            self.f.put('sys/firmware/devicetree/base/compatible',compatible)
            for path,bad in [('etc/rodin-persist-marker','other'),('proc/1/comm','not-systemd'),
                       ('proc/sys/kernel/osrelease','other'),('run/rodin-boot-tag','other'),
                       ('proc/self/mountinfo','0 1 8:12 / / rw - ext4 /dev/sdc12 rw')]:
                with self.subTest(compatible=compatible,path=path):
                    self.f.put(path,bad);self.assertFalse(self.board());self.f.put(path,orig[path])

    def test_rejects_stale_other_epoch_action_and_incomplete_schema(self):
        for update in [dict(epoch='old'),dict(expires_boottime_ms=self.clock),
                       dict(sampled_boottime_ms=self.clock+1),dict(allows_actions=True),
                       dict(view='cards'),dict(identity={'codename':'rodin'}),
                       dict(scope='other'),dict(schema='unknown'),dict(sampled_boottime_ms=True)]:
            with self.subTest(keys=list(update)):
                self.result=lambda r:r.update(update)
                self.assertFalse(self.board())

    def test_absent_exporter_does_not_abort_about(self):
        def missing(*a,**k):raise FileNotFoundError()
        self.assertFalse(self.m['native_board'](self.f.root/'proc',missing))
