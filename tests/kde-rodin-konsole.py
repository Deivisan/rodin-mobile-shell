#!/usr/bin/env python3
"""Host check: build pinned XML and apply the real private seed, not a GUI test."""
import argparse
import configparser
import shutil
import subprocess
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT/'tools/kde-rodin-konsole-chrome.py'
FILES = {'konsoleui.rc': ('mainToolBar', ['new-tab']),
         'sessionui.rc': ('sessionToolbar', ['edit_paste', 'hamburger_menu'])}

def test(source):
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp); home = tmp/'home'; home.mkdir()
        (home/'.config').mkdir()
        profile = tmp/'profile'; profile.mkdir(); (profile/'kde-rodin.enabled').touch()
        for f in ('kde-rodin-konsole-seed.sh', 'Konsole-Rodin.profile'):
            shutil.copy(ROOT/'configs/plasma-rodin-profile'/f, profile/f)
        out = profile/'konsole-rodin-chrome'
        subprocess.run(['python3', BUILD, source, out], check=True)
        for name,(bar,allowed) in FILES.items():
            old, new = ET.parse(source/'desktop'/name).getroot(), ET.parse(out/name).getroot()
            x, y = old.find(f'./ToolBar[@name="{bar}"]'), new.find(f'./ToolBar[@name="{bar}"]')
            assert [a.get('name') for a in y.findall('Action')] == allowed
            old.remove(x); new.remove(y)
            assert ET.tostring(old) == ET.tostring(new), 'menu or context action lost'
        bad = tmp/'invalid'; (bad/'desktop').mkdir(parents=True)
        for name in FILES: shutil.copy(source/'desktop'/name,bad/'desktop'/name)
        with (bad/'desktop/sessionui.rc').open('a') as f: f.write('<!-- different release -->')
        assert subprocess.run(['python3', BUILD, bad, tmp/'invalid-out'],capture_output=True).returncode != 0
        assert not (tmp/'invalid-out').exists()
        prefix = ['bwrap', '--die-with-parent', '--tmpfs', '/', '--ro-bind', '/usr', '/usr',
                  '--symlink','usr/lib','/lib','--symlink','usr/lib64','/lib64','--symlink','usr/bin','/bin',
                  '--dir','/home','--bind',str(home),'/home/lab','--ro-bind',str(profile),'/lab-profile-config',
                  '--clearenv','--setenv','PATH','/usr/bin','--setenv','XDG_RUNTIME_DIR','/lab-runtime','--setenv','HOME']
        tail = ['--','/bin/bash','/lab-profile-config/kde-rodin-konsole-seed.sh']
        assert subprocess.run(prefix+['/tmp']+tail,capture_output=True).returncode != 0
        subprocess.run(prefix+['/home/lab']+tail,check=True)
        cfg=configparser.ConfigParser(); cfg.read(home/'.config/konsolerc')
        name = cfg['Desktop Entry']['DefaultProfile']
        cfg.clear();cfg.read(home/'.local/share/konsole'/name)
        assert cfg['General']['Parent']=='FALLBACK/'
        assert cfg['Appearance']['Font'].startswith('Monospace,11,')
        assert cfg['Scrolling']['ScrollBarPosition']=='2'
        assert 'Command' not in cfg['General'] and 'Environment' not in cfg['General']
        for f in FILES: assert (home/'.local/share/kxmlgui5/konsole'/f).read_bytes()==(out/f).read_bytes()
        (home/'.config/konsolerc').write_text('[Desktop Entry]\nDefaultProfile=chosen.profile\n')
        subprocess.run(prefix+['/home/lab']+tail,check=True)
        assert 'chosen.profile' in (home/'.config/konsolerc').read_text()
    print('PASS profile, exact source pins, chrome, intact menus, stage refusal, real seed CLI, existing config. No GUI or DSI test.')

if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('konsole_source',type=Path)
    test(ap.parse_args().konsole_source)
