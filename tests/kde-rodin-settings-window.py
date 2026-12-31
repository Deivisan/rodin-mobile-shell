#!/usr/bin/env python3
"""Exercise the actual KDE-Rodin profile seed, in a disposable home; never a display."""
import configparser
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / 'tools/kde-rodin-seed.py'
APP = 'org.kde.mobile.plasmasettings'
ID = 'b0ea4614-4317-4a05-b315-f3c4fe0c6c0b'


def run():
    if not shutil.which('bwrap'):
        raise SystemExit('Requires bubblewrap (build host only).')
    with tempfile.TemporaryDirectory() as name:
        base = Path(name)
        apps, home, profile = (base / p for p in ('apps', 'home', 'profile'))
        for path in (apps, home, profile):
            path.mkdir()
        (profile / 'kde-rodin.enabled').touch()
        (home / '.config').mkdir()
        rulefile = home / '.config/kwinrulesrc'
        cmd = ['bwrap', '--die-with-parent', '--tmpfs', '/', '--ro-bind', '/usr', '/usr',
               '--symlink', 'usr/lib', '/lib', '--symlink', 'usr/lib64', '/lib64',
               '--symlink', 'usr/bin', '/bin', '--tmpfs', '/tmp', '--dir', '/lab-runtime',
               '--dir', '/home', '--bind', str(home), '/home/lab',
               '--ro-bind', str(profile), '/lab-profile-config',
               '--ro-bind', str(SEED), '/seed.py', '--ro-bind', str(apps), '/usr/share/applications',
               '--clearenv', '--setenv', 'HOME', '/home/lab', '--setenv', 'XDG_RUNTIME_DIR', '/lab-runtime',
               '--', '/usr/bin/python3', '/seed.py', '--applications', '/usr/share/applications', '--ephemeral-home']
        def seed():
            return json.loads(subprocess.check_output(cmd + ['/home/lab'], text=True))
        assert subprocess.run(cmd + ['/tmp'], capture_output=True).returncode != 0
        assert seed()['settings_window'] == 'settings-not-installed' and not rulefile.exists()
        (apps / f'{APP}.desktop').write_text(
            '[Desktop Entry]\nName=Settings\nType=Application\nExec=plasma-settings\n')
        receipt = seed()
        assert receipt['visible']['settings'] == [APP + '.desktop']
        assert receipt['package_removals'] == 0 and receipt['settings_window'] == 'seeded'
        cfg = configparser.ConfigParser(interpolation=None)
        cfg.optionxform = str
        cfg.read(rulefile)
        rule = dict(cfg[ID])
        assert rule == {
            'Description': 'KDE-Rodin: Mobile Settings', 'wmclass': APP,
            'wmclasscomplete': 'false', 'wmclassmatch': '1', 'types': '1',
            'maximizevert': 'true', 'maximizevertrule': '3',
            'maximizehoriz': 'true', 'maximizehorizrule': '3',
            'decorationpolicy': 'none', 'decorationpolicyrule': '3',
        }, rule
        original = rulefile.read_bytes()
        assert seed()['settings_window'] == 'present' and rulefile.read_bytes() == original
        ruler = '[other]\nwmclass=other\n'
        rulefile.write_text('[General]\n# keep\nOrder=other\nrules=other\n' + ruler)
        assert seed()['settings_window'] == 'seeded'
        saved = rulefile.read_text()
        assert ruler in saved and '# keep\n' in saved
        assert f'Order=other,{ID}\n' in saved and f'rules=other,{ID}\n' in saved
        assert seed()['settings_window'] == 'present' and rulefile.read_text() == saved
        rulefile.write_text('[General][$i]\nOrder=other\n' + ruler)
        saved = rulefile.read_bytes()
        assert seed()['settings_window'] == 'kept-immutable-rules' and rulefile.read_bytes() == saved
    print('PASS seed CLI: scope rejection; app/provider guard; private, exact normal-window rule; '
          'initial work-area max/no frame; idempotence; old/new order; immutable configs. No display tested.')


if __name__ == '__main__':
    run()
