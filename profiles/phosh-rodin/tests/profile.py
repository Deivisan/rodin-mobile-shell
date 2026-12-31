#!/usr/bin/env python3
"""Post-build gate: compare real embedded ARM resources, upstream Stevia catalog and compiled dconf."""
import ast
import configparser
import importlib.util
import json
import math
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
P=Path(__file__).resolve().parents[1]
STAGE=Path(sys.argv.pop(1)) if len(sys.argv)>1 and not sys.argv[1].startswith('-') else None
def read(name): return (P/'data'/name).read_text()
def output(*args,**kw): return sp.check_output(list(map(str,args)),**kw)
class Profile(unittest.TestCase):
    def test_installed_apps(self):
        env = dict(os.environ)
        if STAGE:
            env["PHOSH_APP_TEST_ENTRY"] = str((STAGE / "usr/lib/phosh-rodin/setup.py").resolve())
        sp.run([sys.executable, P / "tests/apps.py"], env=env, check=True)

    def test_only_dsi_scaled(self):
        c=configparser.ConfigParser(); c.read_string(read('phoc.ini'))
        self.assertEqual(c.sections(),['core','output:DSI-1'])
        self.assertFalse(c.getboolean('core','xwayland'))
        z=c.getfloat('output:DSI-1','scale'); self.assertEqual(z,3.125)
        self.assertEqual([round(v/z) for v in (1220,2712)], [390,868])
        self.assertEqual([math.floor(571/z),math.ceil(649/z),math.ceil(102/z)],[182,208,33])
    def test_runtime_cutout_projection(self):
        with tempfile.TemporaryDirectory() as d:
            binary = Path(d) / 'project-cutout'
            sp.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror',
                    P / 'tests/project-cutout.c', '-lm', '-o', binary], check=True)
            sp.run([binary], check=True)
    def test_topbar_reserves_safe_height(self):
        with tempfile.TemporaryDirectory() as d:
            binary=Path(d)/"topbar"
            sp.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-I",P/"data",
                    P/"tests/topbar.c","-lm","-o",binary],check=True)
            sp.run([binary],check=True)
    def test_panel_probe_fixed_native_entry(self):
        import hashlib
        with tempfile.TemporaryDirectory() as temp:
            stage = STAGE or Path(temp)/"stage"
            if not STAGE:
                sp.run([P/"stage.sh","--bundle-legacy",stage],check=True)
            entry=stage/"usr/lib/phosh-rodin/panel-probe.py"
            probe = __import__("runpy").run_path(str(entry))
            for name,digest in probe["CHECKSUMS"].items():
                path=stage/"usr/share/rodin-host-capabilities"/name
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),digest)
            p = sp.run([sys.executable,'-I','-B',entry,'/tmp/fake-dt'], capture_output=True, timeout=3)
            self.assertEqual(p.returncode,3)
            self.assertEqual(p.stdout,b'')
    def test_session_locale(self):
        env = dict(os.environ)
        if STAGE:
            env["PHOSH_LOCALE_TEST_ENTRY"] = str(STAGE/"usr/lib/phosh-rodin/session-locale")
        sp.run([sys.executable,P/"tests/session-locale.py"],env=env,check=True)
    def test_optional_radio_presence(self):
        sp.run(["/usr/bin/python3", P / "tests/radio.py"], check=True)
    def test_touch_layout(self):
        j=json.loads(read('br.json')); self.assertEqual(j['locale'],'pt-BR')
        keys=lambda row: ''.join(k[0] for k in row)
        for i,(row,label) in enumerate([('asdfghjklç',''),('ASDFGHJKLÇ','shift')]):
            l=j['levels'][i]
            self.assertEqual(l['level'],label); self.assertEqual(keys(l['rows'][1]),row)
            self.assertEqual(keys(l['rows'][3]),', .')
            self.assertNotRegex(str(l),'(?i)Control|Tab|Escape')
        self.assertIn('ã',j['levels'][0]['rows'][1][0])
    def test_lockscreen_notification_default(self):
        # Same real desktop schema/reader as Phosh 0.59. Do not read an active
        # user's settings or assert that a lock was displayed or authenticated.
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            stage = STAGE or root / 'stage'
            if not STAGE:
                sp.run([P / 'stage.sh', stage], check=True)
            profile = root / 'profile'
            profile.write_text('file-db:' + str((stage / 'usr/share/phosh-rodin/defaults').resolve()) + '\n')
            env = dict(os.environ, HOME=d, XDG_CONFIG_HOME=d, XDG_RUNTIME_DIR=d,
                       GSETTINGS_BACKEND='dconf', DCONF_PROFILE=str(profile))
            self.assertEqual(output('gsettings', 'get', 'org.gnome.desktop.notifications',
                                    'show-in-lock-screen', env=env).decode().strip(), 'false')
    def test_lockart(self):
        asset = (STAGE/'usr/share/phosh-rodin/lockscape.svg') if STAGE else (P/'data/lockscape.svg')
        sp.run(['/usr/bin/python3', P/'tests/lock-contrast.py', asset], check=True)
        xml=ET.fromstring(asset.read_bytes())
        self.assertFalse(any(el.tag.endswith(('text','image','script','foreignObject')) for el in xml.iter()))
    def test_app_policy(self):
        spec=importlib.util.spec_from_file_location('phosh_rodin_setup',P/'bin/setup.py')
        mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        exists={'firefox.desktop','org.telegram.desktop.desktop','vlc.desktop','calculator.desktop'}
        self.assertEqual(mod.available(mod.GROUPS,exists.__contains__),['firefox.desktop','org.telegram.desktop.desktop','vlc.desktop'])
        self.assertEqual(mod.available(mod.GROUPS,lambda _:False),[])
    def test_xdg_places(self):
        env = dict(os.environ)
        if STAGE:
            env["PHOSH_PLACES_TEST_ENTRY"] = str((STAGE / "usr/lib/phosh-rodin/places.py").resolve())
        sp.run([sys.executable, P / "tests/places.py"], env=env, check=True)
    def test_compiled_dconf(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            if STAGE: folder=STAGE
            else:
                folder=root/'stage'; sp.run([P/'stage.sh',folder],check=True)
            packed=folder/'usr/share/phosh-rodin'
            profile=root/'profile'; profile.write_text('file-db:'+str(packed/'defaults')+'\n')
            env={**os.environ,'DCONF_PROFILE':str(profile),'XDG_CONFIG_HOME':d,'HOME':d}
            expect={'mobi/phosh/shell/favorites':'@as []','mobi/phosh/shell/force-adaptive':'@as []','mobi/phosh/shell/shell-layout':"'device'",'org/gnome/desktop/screensaver/lock-enabled':'true','mobi/phosh/shell/lockscreen/require-unlock':'true','org/gnome/desktop/input-sources/sources':"[('xkb', 'br')]",'org/gnome/desktop/wm/preferences/button-layout':"':close'",'org/gnome/desktop/interface/font-name':"'Noto Sans 11'",'mobi/phosh/osk/terminal/shortcuts':"['Tab', 'Escape', '<ctrl>', 'Left', 'Right']"}
            for key in ('screensaver/picture-uri', 'background/picture-uri', 'background/picture-uri-dark'):
                expect['org/gnome/desktop/' + key] = "'file:///usr/share/phosh-rodin/lockscape.svg'"
            for k,v in expect.items(): self.assertEqual(output('dconf','read','/'+k,env=env).decode().strip(),v)
    @unittest.skipUnless(STAGE,'real ELFs & catalog only in ARM post-build stage')
    def test_arm_payload(self):
        usr=STAGE/'usr'; ph=usr/'lib/phosh/phosh'; osk=usr/'bin/phosh-osk-stevia'
        optional_radios = ['mobile-data-quick-setting', 'wifi-hotspot-quick-setting']
        plugins = []
        for name in optional_radios:
            matches = list((usr / 'lib').rglob(f'libphosh-plugin-{name}.so'))
            self.assertEqual(len(matches), 1, f'missing/ambiguous: {name}')
            plugins.extend(matches)
        for elf in [ph,osk,*plugins]:
            self.assertIn('AArch64',output('readelf','-h',elf).decode())
        for elf,path,filename in [(ph,'/mobi/phosh/gmobile/devices/display-panels/xiaomi,rodin.json','xiaomi,rodin.json'),(osk,'/mobi/phosh/stevia/layouts/br.json','br.json')]:
            self.assertEqual(json.loads(output('gresource','extract',elf,path)),json.loads(read(filename)))
        sp.run([sys.executable, P / "tests/terminal.py", "--elf", osk], check=True)
        cat=json.loads((usr/'share/phosh-osk-stevia/layouts.json').read_text())['layouts']
        self.assertFalse(any(x['layout-id']=='terminal+br' for x in cat))
        self.assertTrue(any(x['layout-id']=='br' and x['language']=='pt-BR' for x in cat))
        self.assertIn(b'rodin-native-panel-v1',ph.read_bytes())
        self.assertIn('bind-source="batteryinfo"',output('gresource','extract',ph,'/mobi/phosh/ui/quick-settings.ui').decode())
if __name__=='__main__':
    unittest.main(verbosity=2)
