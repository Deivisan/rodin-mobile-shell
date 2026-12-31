#!/usr/bin/env python3
"""Real private seed, exact upstream layout assembly and modeled Plasma scripting contract."""
import argparse
import hashlib
import importlib.util
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
ASSEMBLER=ROOT/'tools/plasma-rodin-profile-assemble.py'
spec=importlib.util.spec_from_file_location('assembler',ASSEMBLER);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def test(source,kread):
    lock=m.lock_from(m.LOCK); lm=lock['folio_home_layout']
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d);target=tmp/'target';stage=tmp/'stage'
        original=target/lm['path'];original.parent.mkdir(parents=True)
        original.write_bytes(subprocess.check_output(['git','-C',str(source),'show','31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0:shell/contents/layout.js']))
        config=stage/'config';config.mkdir(parents=True)
        snippet=config/'folio-home-seed.js';shutil.copy(ROOT/'configs/plasma-rodin-profile/folio-home-seed.js',snippet)
        m.prepare_folio_home(target,stage,lock)
        layout=stage/'kde-overlays'/lm['path']
        assert hashlib.sha256(layout.read_bytes()).hexdigest()==lm['patched']
        assert original.read_bytes()+b'\n'+snippet.read_bytes()==layout.read_bytes()
        # Wrong baseline never emits a new candidate or marker.
        wrong=tmp/'wrong';(wrong/'config').mkdir(parents=True);shutil.copy(snippet,wrong/'config/folio-home-seed.js')
        original.write_bytes(b'other')
        try:m.prepare_folio_home(target,wrong,lock);raise AssertionError('accepted unknown layout')
        except ValueError:assert not (wrong/'config/kde-rodin-folio-home.enabled').exists()
        home=tmp/'home';home.mkdir()
        apps=tmp/'apps';apps.mkdir()
        ids={'firefox':'WebBrowser','google-chrome':'WebBrowser','org.ladybird.Ladybird':'WebBrowser',
             'org.telegram.desktop':'Network','vlc':'AudioVideo','ai.opencode.desktop.dev':'Development',
             'org.kde.mobile.plasmasettings':'Settings','vim':'Utility','Noctalia':'Utility'}
        for app,cat in ids.items():
            (apps/f'{app}.desktop').write_text(f'[Desktop Entry]\nType=Application\nName={app}\nExec=/usr/bin/true\nCategories={cat};\n')
        (apps/'hidden.desktop').write_text('[Desktop Entry]\nType=Application\nName=Hidden\nExec=/usr/bin/true\nCategories=WebBrowser;\nHidden=true\n')
        (config/'kde-rodin.enabled').touch()
        cmd=['bwrap','--die-with-parent','--tmpfs','/','--ro-bind','/usr','/usr','--symlink','usr/lib','/lib',
             '--symlink','usr/lib64','/lib64','--symlink','usr/bin','/bin','--dir','/home','--bind',str(home),'/home/lab',
             '--dir','/lab-runtime','--ro-bind',str(config),'/lab-profile-config','--ro-bind',str(apps),'/usr/share/applications',
             '--ro-bind',str(ROOT/'tools/kde-rodin-seed.py'),'/seed.py','--clearenv','--setenv','HOME','/home/lab',
             '--setenv','XDG_RUNTIME_DIR','/lab-runtime','--','/usr/bin/python3','/seed.py',
             '--ephemeral-home','/home/lab','--applications','/usr/share/applications']
        receipt=json.loads(subprocess.check_output(cmd,text=True));assert receipt['package_removals']==0
        seed=home/'.config/rodin-folio-home.ini'
        def read(key):
            return subprocess.check_output([str(kread),'--file',str(seed),'--group','RodinHome','--key',key],text=True).strip()
        dock=read('dock');page=read('page')
        assert json.loads(dock)==['firefox.desktop','org.telegram.desktop.desktop','vlc.desktop','org.kde.mobile.plasmasettings.desktop']
        assert set(json.loads(page))=={'ai.opencode.desktop.dev.desktop','google-chrome.desktop','org.ladybird.Ladybird.desktop'}
        old=seed.read_bytes()
        subprocess.run([shutil.which('node') or 'node',str(ROOT/'tests/kde-rodin-home.js'),str(layout),dock,page],check=True)
        subprocess.check_output(cmd,text=True);assert old==seed.read_bytes()
        seed.write_bytes(b'[RodinHome]\ndock=[]\npage=[]\n')
        subprocess.check_output(cmd,text=True);assert seed.read_bytes()==b'[RodinHome]\ndock=[]\npage=[]\n'
        print('PASS private seed, actual KConfig JSON readback, real app discovery/no fake entries, pinned overlay, stale/legacy/explicit empty preservation.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plasma_mobile',type=Path);p.add_argument('--kreadconfig',type=Path,default=Path('/usr/bin/kreadconfig6'))
    a=p.parse_args();test(a.plasma_mobile,a.kreadconfig)
