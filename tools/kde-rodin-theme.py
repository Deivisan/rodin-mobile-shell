#!/usr/bin/env python3
"""Report theme pairing in a disposable KDE-Rodin profile before the shell starts."""
import argparse
import json
import os
from pathlib import Path
import subprocess

HOME = Path('/home/lab')
CONF = HOME / '.config'
THEMES = Path('/usr/share/plasma/desktoptheme')
SCHEMES = {'BreezeLight': 'light', 'BreezeDark': 'dark'}
FIXED = {'breeze-light': 'light', 'breeze-dark': 'dark'}

def isolated():
    return (os.environ.get('HOME') == str(HOME) and HOME.resolve() == HOME
            and os.environ.get('XDG_CONFIG_HOME') == str(CONF) and CONF.resolve() == CONF
            and os.environ.get('XDG_RUNTIME_DIR') == '/lab-runtime'
            and Path('/lab-profile-config/kde-rodin.enabled').is_file())

def read(file, group, key, default):
    return subprocess.check_output(['/usr/bin/kreadconfig6','--file',file,'--group',group,
                                   '--key',key,'--default',default],text=True,timeout=4).strip()

def palette():
    scheme = read('kdeglobals','General','ColorScheme','unset')
    shell = read('plasmarc','Theme','name','default')
    app = SCHEMES.get(scheme,'other')
    adaptive_available = (THEMES/'default/metadata.json').is_file() and not (THEMES/'default/colors').exists()
    if shell == 'default':
        result = 'adaptive-configured' if adaptive_available else 'adaptive-not-proven'
    elif shell in FIXED:
        result = ('fixed-breeze-unclassified-app' if app == 'other' else
                  'same-fixed-breeze' if FIXED[shell] == app else 'split-fixed-breeze')
    else:
        result = 'custom-preserved'
    return {'app':app,'shell':shell if shell == 'default' or shell in FIXED else 'custom',
            'pairing':result,'adaptive_available':adaptive_available,'panel_pixels':'NOT_TESTED'}

def follow():
    old = palette()
    if not old['adaptive_available'] or old['shell'] == 'custom':
        raise ValueError('adaptive Breeze not available or explicit custom theme; no change')
    # No app scheme, global look-and-feel, wallpaper, or custom theme change.
    # The launcher calls us ONLY before starting private plasmashell.
    # KConfig also respects immutable keys; verify effective readback.
    if old['shell'] != 'default':
        subprocess.run(['/usr/bin/kwriteconfig6','--file','plasmarc','--group','Theme',
                        '--key','name','default'],check=True,timeout=4)
    out = palette()
    if out['shell'] != 'default' or out['app'] != old['app']:
        raise ValueError('adaptive theme did not take effect, possibly immutable; do not claim success')
    out['change'] = 'none' if old['shell'] == 'default' else 'follow-app-colors'
    return out

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--follow-breeze', action='store_true',
                   help='Explicit opt-in before starting shell: fixed Breeze -> adaptive Breeze, private profile only')
    a = p.parse_args()
    if not isolated():
        p.error('requires disposable KDE-Rodin profile, no personal HOME access')
    try:
        # Do not follow config symlinks even inside the temporary profile.
        if any((CONF/name).is_symlink() for name in ('plasmarc','kdeglobals')):
            raise ValueError('unexpected config symlink')
        out = follow() if a.follow_breeze else palette()
        print(json.dumps(out))
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        p.error(str(e))
if __name__ == '__main__':
    main()
