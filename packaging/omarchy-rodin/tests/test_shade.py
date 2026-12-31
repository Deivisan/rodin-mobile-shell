"""Prepared components and passive audio behavior; no phone/seat/network."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

P = Path(__file__).resolve().parents[1]
UPSTREAM = os.environ.get('RODIN_OMARCHY_UPSTREAM')
QT = os.environ.get('RODIN_QMLTESTRUNNER')

@unittest.skipUnless(UPSTREAM,'set RODIN_OMARCHY_UPSTREAM to pinned checkout')
class Shade(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.out=self.root/'profile'
        subprocess.run([sys.executable,P/'prepare.py',UPSTREAM,self.out],check=True)
        self.mobile=self.out/'overlay/mobile'
    @unittest.skipUnless(shutil.which('node'),'Node required for QML handler replay')
    def test_status_handlers(self):
        subprocess.run(['node',P/'tests/shade-state.cjs',self.out],check=True,timeout=5)
    def test_audio_status_never_writes_on_output_change(self):
        spec=importlib.util.spec_from_file_location('shade_volume',self.mobile/'volume.py')
        v=importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
        for api,name,kind in [('alsa','real-alsa','alsa'),('bluez5','headset','bluez5'),
                              ('alsa','auto_null','virtual'),(None,'unknown','unknown')]:
            nodes=[{'id':11,'type':'PipeWire:Interface:Node','info':{'props':{'node.name':name,'media.class':'Audio/Sink','device.api':api}}},
                {'metadata':[{'key':'default.audio.sink','value':{'name':name}}]}]
            def wp(*a):
                self.assertEqual(a[0],'get-volume');return 'Volume: 0.40'
            with patch.object(v,'pw_dump',return_value=nodes),patch.object(v,'follow_output',side_effect=AssertionError('status wrote')),patch.object(v,'wpctl',side_effect=wp):
                s=v.main([]); self.assertEqual(s['outputKind'],kind);self.assertEqual(s['percent'],40)
    @unittest.skipUnless(QT,'set RODIN_QMLTESTRUNNER for real Qt Quick')
    def test_actual_quick_toggle(self):
        fixture=self.root/'fixture';shutil.copytree(P/'tests/shade',fixture)
        shutil.copyfile(self.mobile/'QuickToggle.qml',fixture/'QuickToggle.qml')
        shutil.copyfile(P/'tests/modal/qmldir',fixture/'qmldir')
        theme=(P/'tests/modal/MobileTheme.qml').read_text().replace('    function radius(n)', '    readonly property color muted: "#384958"\n    function radius(n)')
        (fixture/'MobileTheme.qml').write_text(theme)
        runtime=self.root/'runtime';runtime.mkdir(mode=0o700)
        env={**os.environ,'QT_QPA_PLATFORM':'offscreen','QT_QUICK_BACKEND':'software','XDG_RUNTIME_DIR':str(runtime),'XDG_CACHE_HOME':str(self.root/'cache')}
        subprocess.run([QT,'-input',fixture,'-o','-,txt'],env=env,check=True,timeout=40)
