import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent


def source(name):
    loader = importlib.machinery.SourceFileLoader(name, str(ROOT/name))
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


launcher = source('niri-rodin')
ui = source('niri-rodin-ui')
geom = source('panel_geometry.py')
profile = json.loads((ROOT/'panel-profile.json').read_text())


class TestNiri(unittest.TestCase):
    def test_no_guess_on_other_boards_outputs_or_modes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            dt = root/'compatible'; drm = root/'drm'; drm.mkdir()
            dsi = drm/'card0-DSI-1'; dsi.mkdir()
            (dsi/'status').write_text('connected\n')
            (dsi/'modes').write_text('1220x2712\n')
            dt.write_bytes(b'other,rodin\0')
            self.assertIsNone(launcher.panel(drm,dt,profile))
            dt.write_bytes(b'xiaomi,rodin\0mediatek,mt6899\0')
            self.assertEqual(launcher.panel(drm,dt,profile),'DSI-1')
            ext = drm/'card0-HDMI-A-1'; ext.mkdir(); (ext/'status').write_text('connected\n')
            self.assertIsNone(launcher.panel(drm,dt,profile))
            (ext/'status').write_text('disconnected\n'); (dsi/'modes').write_text('1080x2400\n')
            self.assertIsNone(launcher.panel(drm,dt,profile))

    def test_recorded_generic_mtk_dt_needs_complete_native_cohort(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); drm=root/'sys/class/drm'; dsi='sys/class/drm/card0-DSI-1/'
            dt=root/'sys/firmware/devicetree/base/compatible'
            files={
                'sys/firmware/devicetree/base/compatible':'mediatek,MT6899\0',
                'etc/os-release':'ID=archarm', 'proc/1/comm':'systemd',
                'proc/self/mountinfo':'42 1 8:94 / / rw - ext4 /dev/sdc94 rw\n',
                'proc/sys/kernel/osrelease':'6.6.166-android15-8-maybe-dirty-rodin-arch1',
                'etc/rodin-persist-marker':'rodin-arch-root94-populated-2026-12-25',
                'run/rodin-boot-tag':json.loads((ROOT/'catalog.json').read_text())['target']['cohort_tag'],
                dsi+'status':'connected',dsi+'modes':'1220x2712\n'}
            for file,value in files.items():
                q=root/file;q.parent.mkdir(exist_ok=True,parents=True);q.write_text(value)
            probe=lambda: launcher.panel(drm,dt,profile,root,ROOT)
            self.assertEqual(probe(),'DSI-1')
            for file in ('etc/rodin-persist-marker','proc/self/mountinfo','run/rodin-boot-tag',
                         'sys/firmware/devicetree/base/compatible','proc/sys/kernel/osrelease'):
                q=root/file; original=q.read_text();q.write_text('other')
                self.assertIsNone(probe(),file);q.write_text(original)
            q=root/'run/systemd/container';q.parent.mkdir();q.touch()
            self.assertIsNone(probe())

    def test_bounds(self):
        d = {'current_mode':0,'modes':[{'width':1220,'height':2712}],
             'logical':{'transform':'Normal','width':1220,'height':2712}}
        self.assertEqual(ui.bar_height({'DSI-1':d},'DSI-1',profile,geom.project),102)
        self.assertEqual(ui.bar_height({'DSI-1':d,'DP-1':d},'DSI-1',profile,geom.project),44)
        self.assertEqual(ui.bar_height({'winit':d},None,profile,geom.project),44)
        d['logical'].update(width=390,height=868)
        self.assertEqual(ui.bar_height({'DSI-1':d},'DSI-1',profile,geom.project),44)
        d['logical']['transform']='90'
        self.assertEqual(ui.bar_height({'DSI-1':d},'DSI-1',profile,geom.project),44)
        d['current_mode']=99
        self.assertEqual(ui.bar_height({'DSI-1':d},'DSI-1',profile,geom.project),44)

    def test_touch_actions_independent_of_hardware_indicators(self):
        top, bottom = ui.build_bars(44)
        self.assertEqual(top['modules-center'], [])
        self.assertEqual(bottom['custom/overview']['on-click'], 'niri msg action toggle-overview')
        for key in ('prev','next','apps','overview','osk'):
            self.assertIn('custom/'+key, bottom['modules-center'])
        self.assertNotIn('battery', json.dumps([top,bottom]))
        self.assertNotIn('network', json.dumps([top,bottom]))
        self.assertEqual(len(set(x[1] for x in ui.APPS)),6)

    def test_osk_only_toggles_known_session_state(self):
        with patch.object(ui,'osk_visible',return_value=None), patch.object(ui.subprocess,'run') as run:
            self.assertEqual(ui.osk(True),1); run.assert_not_called()
            self.assertEqual(ui.osk(False)['class'],'unavailable')
        for before,after in [(True,'false'),(False,'true')]:
            with patch.object(ui,'osk_visible',return_value=before), patch.object(ui.subprocess,'run') as run:
                run.return_value.returncode=0
                self.assertEqual(ui.osk(True),0)
                self.assertEqual(run.call_args.args[0][-3:],['SetVisible','b',after])
        for raw,rc,want in [('b true\n',0,True),('b false\n',0,False),('b false',1,None),('unknown',0,None)]:
            with patch.object(ui.subprocess,'run',return_value=subprocess.CompletedProcess([],rc,raw,'')):
                self.assertIs(ui.osk_visible(),want)

    def test_nested_never_sets_scale_and_uses_private_bus(self):
        with tempfile.TemporaryDirectory() as rd, patch.object(launcher,'DATA',ROOT), \
             patch.dict(os.environ,{'XDG_RUNTIME_DIR':rd,'WAYLAND_DISPLAY':'parent-socket','DISPLAY':':1',
                                     'RODIN_NIRI_DSI':'forged','NIRI_SOCKET':'parent-ipc'},clear=True), \
             patch.object(launcher,'panel',side_effect=AssertionError('parent board must not be examined')):
            seen=[]
            def run(cmd,**kwargs):
                seen.append((cmd,Path(cmd[cmd.index('--config')+1]).read_text(),kwargs['env']))
                return subprocess.CompletedProcess(cmd,0)
            with patch.object(launcher.subprocess,'run',side_effect=run):
                self.assertEqual(launcher.launch(['--nested']),0)
                with self.assertRaises(SystemExit): launcher.launch([])
            self.assertEqual(seen[0][0][:3], ['niri','validate','--config'])
            self.assertEqual(seen[1][0][:3], ['dbus-run-session','--','niri'])
            self.assertNotIn('output "DSI-',seen[0][1]); self.assertNotIn('RODIN_NIRI_DSI',seen[0][2])
            self.assertNotIn('--session',seen[1][0]); self.assertNotIn('NIRI_SOCKET',seen[1][2])

    def test_no_parent_activation(self):
        with patch.dict(os.environ,{'WAYLAND_DISPLAY':'child-1','XDG_SESSION_TYPE':'wayland'},clear=True), \
             patch.object(ui.subprocess,'run',return_value=subprocess.CompletedProcess([],0)) as run:
            self.assertTrue(ui.activation_env()); cmd=run.call_args.args[0]
            self.assertIn('DISPLAY=',cmd); self.assertIn('WAYLAND_DISPLAY=child-1',cmd)
            self.assertIn('QT_QPA_PLATFORM=wayland',cmd); self.assertNotIn('--systemd',cmd)


if __name__ == '__main__':
    unittest.main()
