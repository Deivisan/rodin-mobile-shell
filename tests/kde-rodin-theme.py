#!/usr/bin/env python3
"""Exercise real KConfig commands and profile scope; no visual/theme runtime proof."""
from pathlib import Path
import argparse
import json
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
TOOL=ROOT/'tools/kde-rodin-theme.py'

def test(bin_dir, libplasma):
    rev=subprocess.check_output(['git','-C',str(libplasma),'rev-parse','HEAD'],text=True).strip()
    assert rev=='3e0d12038f6e78a8f5f7cefeb1b1a7e5bd969f0c'
    source=libplasma/'src/desktoptheme'
    assert not (source/'breeze/colors').exists()
    assert all((source/theme/'colors').is_file() for theme in ['breeze-light','breeze-dark'])
    with tempfile.TemporaryDirectory() as d:
        temp=Path(d)
        home=temp/'home'; conf=home/'.config'; conf.mkdir(parents=True)
        profile=temp/'profile';profile.mkdir();(profile/'kde-rodin.enabled').touch()
        themes=temp/'themes';themes.mkdir()
        (themes/'default').mkdir()
        # Only metadata presence is relevant for the helper; do not claim a
        # renderer load from this fixture. Preserve exact upstream colors files.
        (themes/'default/metadata.json').write_text('{}')
        for theme in ['breeze-light','breeze-dark']:
            p=themes/theme;p.mkdir()
            (p/'colors').write_bytes((source/theme/'colors').read_bytes())
        etc=temp/'etc';etc.mkdir()
        (etc/'xdg').mkdir()
        base=['bwrap','--die-with-parent','--tmpfs','/','--ro-bind','/usr','/usr',
              '--symlink','usr/lib','/lib','--symlink','usr/lib64','/lib64','--symlink','usr/bin','/bin',
              '--tmpfs','/usr/share','--tmpfs','/usr/bin','--ro-bind',str(Path('/usr/bin/python3').resolve()),'/usr/bin/python3',
              '--dir','/home','--bind',str(home),'/home/lab','--dir','/lab-runtime',
              '--ro-bind',str(profile),'/lab-profile-config','--ro-bind',str(TOOL),'/theme.py',
              '--ro-bind',str(themes),'/usr/share/plasma/desktoptheme','--ro-bind',str(etc),'/etc',
              '--ro-bind',str(bin_dir/'kreadconfig6'),'/usr/bin/kreadconfig6',
              '--ro-bind',str(bin_dir/'kwriteconfig6'),'/usr/bin/kwriteconfig6',
              '--clearenv','--setenv','XDG_RUNTIME_DIR','/lab-runtime','--setenv','XDG_CONFIG_HOME','/home/lab/.config',
              '--setenv','XDG_CONFIG_DIRS','/home/lab/.config/plasma-mobile:/etc/xdg',
              '--setenv','HOME']
        call=lambda *opts,home='/home/lab':subprocess.run(base+[home,'--','/usr/bin/python3','/theme.py',*opts],capture_output=True,text=True)
        def invoke(*opts):
            p=call(*opts);assert not p.returncode,p.stderr
            return json.loads(p.stdout)
        app=conf/'kdeglobals'; shell=conf/'plasmarc'
        app.write_text('[General]\nColorScheme=BreezeLight\n[KDE]\nLookAndFeelPackage=custom-mobile\n')
        oldapp=app.read_bytes()
        shell.write_text('[Theme]\nname=breeze-dark\n[Other]\nKeep=true\n')
        old= shell.read_bytes()
        assert call('--follow-breeze',home='/tmp').returncode != 0
        assert invoke()['pairing']=='split-fixed-breeze' and old==shell.read_bytes()
        assert invoke('--follow-breeze')['pairing']=='adaptive-configured'
        assert b'Keep=true' in shell.read_bytes() and app.read_bytes()==oldapp
        assert invoke('--follow-breeze')['change']=='none'
        app.write_text('[General]\nColorScheme=BreezeDark\n')
        assert invoke()['pairing']=='adaptive-configured' and invoke()['app']=='dark'
        shell.write_text('[Theme]\nname=breeze-dark\n')
        assert invoke()['pairing']=='same-fixed-breeze'
        app.write_text('[General]\nColorScheme=custom-colors\n')
        assert invoke()['pairing']=='fixed-breeze-unclassified-app'
        shell.write_text('[Theme]\nname=custom-shell\n')
        assert invoke()['pairing']=='custom-preserved'
        old=shell.read_bytes(); assert call('--follow-breeze').returncode!=0 and old==shell.read_bytes()
        shell.write_text('[Theme][$i]\nname=breeze-light\n')
        old=shell.read_bytes(); assert call('--follow-breeze').returncode!=0 and old==shell.read_bytes()
        shell.unlink()
        assert invoke()['pairing']=='adaptive-configured' and not shell.exists()
        (themes/'default/colors').touch()
        assert invoke()['pairing']=='adaptive-not-proven'
        assert call('--follow-breeze').returncode!=0 and not shell.exists()
        shell.symlink_to(app)
        assert call('--follow-breeze').returncode!=0
    print('PASS real KConfig: split light/dark, read-only default, explicit private follow, both schemes, idempotence, custom/immutable/missing-adaptive refusal, preserved other settings, scope/symlink rejection; no actual panel proof.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('kconfig_bin',type=Path)
    p.add_argument('libplasma',type=Path)
    a=p.parse_args();test(a.kconfig_bin.resolve(),a.libplasma.resolve())
