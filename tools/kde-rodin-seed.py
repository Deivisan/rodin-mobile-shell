#!/usr/bin/env python3
"""Seed ONLY a disposable KDE-Rodin HOME, never /etc, /usr, accounts or packages."""
from pathlib import Path
import argparse, configparser, json, os, re, shlex, shutil

def ini():
    c=configparser.ConfigParser(interpolation=None,strict=False,delimiters=('=',)); c.optionxform=str;return c

def read_desktop(f):
    c=ini()
    try:
        c.read(f,encoding='utf-8')
        return dict(c['Desktop Entry'])
    except (UnicodeError,KeyError,configparser.Error):
        return {}

def desktop_visible(d):
    return d.get('Type')=='Application' and d.get('Hidden','false').lower()!='true' and d.get('NoDisplay','false').lower()!='true'

def seed_folio_home(config, found, apps):
    """Order only the real, curated desktop IDs; create no fake apps or widgets."""
    target = config/'rodin-folio-home.ini'
    if target.exists() or target.is_symlink():
        return
    # The first-use Home must not materialize a false-positive app or a hidden
    # desktop's TryExec failure even when its role matched the drawer catalog.
    entries={'-'.join(p.relative_to(apps).parts): read_desktop(p) for p in apps.rglob('*.desktop')}
    def usable(id, kind):
        d=entries.get(id,{})
        if not desktop_visible(d):
            return False
        desktop_names=set(os.environ.get('XDG_CURRENT_DESKTOP','KDE').split(':'))
        only=set(d.get('OnlyShowIn','').split(';'))-{''}
        exclude=set(d.get('NotShowIn','').split(';'))-{''}
        if (only and not desktop_names & only) or desktop_names & exclude:
            return False
        if kind=='opencode' and id!='ai.opencode.desktop.dev.desktop' and d.get('Name','').casefold() not in ('opencode','opencode dev','opencode desktop'):
            return False
        trial=d.get('TryExec','')
        if trial and not shutil.which(trial):
            return False
        if d.get('DBusActivatable','').lower()=='true':
            return True
        try:
            exe=shlex.split(d.get('Exec',''))
        except ValueError:
            return False
        return bool(exe and shutil.which(exe[0]))
    found={kind:[id for id in ids if usable(id,kind)] for kind,ids in found.items()}
    browsers = found['browser']
    browser = next((b for b in browsers if b == 'firefox.desktop'), next(iter(browsers), None))
    dock = [browser] if browser else []
    for kind in ('telegram', 'vlc', 'settings', 'opencode'):
        if found[kind] and len(dock) < 4:
            dock.append(found[kind][0])
    remaining = [id for kind in ('opencode', 'browser', 'telegram', 'vlc', 'settings')
                 for id in found[kind] if id not in dock][:8]
    target.write_text('[RodinHome]\ndock=' + json.dumps(dock,separators=(',',':'))
                      + '\npage=' + json.dumps(remaining,separators=(',',':')) + '\n')
    target.chmod(0o600)

def role(name,d):
    # No guessed launch commands or providers. Preserve browsers as a category.
    if name in ('firefox.desktop','google-chrome.desktop','org.ladybird.Ladybird.desktop') or 'WebBrowser' in d.get('Categories','').split(';'): return 'browser'
    if name in ('org.telegram.desktop.desktop','telegramdesktop.desktop','telegram-desktop.desktop'): return 'telegram'
    if name in ('vlc.desktop','org.videolan.VLC.desktop'): return 'vlc'
    if 'opencode' in name.casefold() or d.get('Name','').casefold() in ('opencode','opencode dev','opencode desktop'): return 'opencode'
    # Mobile Settings is OS UI, not a replaceable end-user app.
    if name=='org.kde.mobile.plasmasettings.desktop': return 'settings'
    return None

def kit(home, apps):
    config=home/'.config'; config.mkdir(exist_ok=True)
    data=home/'.local/share/applications'; data.mkdir(parents=True,exist_ok=True)
    found={x:[] for x in ('browser','telegram','opencode','vlc','settings')}; masked=[]
    for f in sorted(apps.rglob('*.desktop')):
        d=read_desktop(f)
        if not desktop_visible(d): continue
        name='-'.join(f.relative_to(apps).parts);kind=role(name,d)
        if kind:
            found[kind].append(name);continue
        # NoDisplay, not Hidden: named D-Bus and MIME activation remains intact.
        # Preserve all translations, Exec, TryExec, action groups and service MIME.
        text=f.read_text(); rows=text.splitlines(keepends=True)
        start=next(i for i,row in enumerate(rows) if row.strip()=='[Desktop Entry]')
        end=next((i for i,row in enumerate(rows[start+1:],start+1) if row.startswith('[')),len(rows))
        rows[start+1:end]=['NoDisplay=true\n']+[row for row in rows[start+1:end] if row.partition('=')[0].strip()!='NoDisplay']
        (data/name).write_text(''.join(rows));masked.append(name)
    if Path('/lab-profile-config/kde-rodin-folio-home.enabled').is_file():
        seed_folio_home(config, found, apps)
    # No fictitious mail/calendar/editor. Explicit negative associations avoid
    # accidental fallback to Firefox/Vim in a desktop preseed (issue 13).
    pref=ini();pref['Default Applications']={};pref['Removed Associations']={}
    browsers=found['browser'];browser=next((b for b in browsers if b.lower()=='firefox.desktop'),next(iter(browsers),None))
    if browser:
        for m in ('text/html','application/xhtml+xml','x-scheme-handler/http','x-scheme-handler/https'):
            pref['Default Applications'][m]=browser+';'
        pref['Removed Associations']['x-scheme-handler/mailto']=';'.join(browsers)+';'
    for m in ('text/calendar','text/plain'):
        pref['Removed Associations'][m]='vim.desktop;gvim.desktop;'
    if found['vlc']:
        for m in ('video/mp4','video/webm','video/x-matroska','video/mpeg','video/quicktime'):
            pref['Default Applications'][m]=found['vlc'][0]+';'
    with (config/'mimeapps.list').open('w') as f: pref.write(f,space_around_delimiters=False)
    (config/'kxkbrc').write_text('[Layout]\nUse=true\nModel=abnt2\nLayoutList=br\n')
    (config/'plasmakeyboardrc').write_text('[General]\nenabledLocales=pt_BR\npanelFillScreenWidth=true\n')
    # PowerDevil 6.8.4: exact KConfig groups, seconds, PowerButtonAction::NoAction=0.
    # Never touch login/lock/security, actual battery thresholds or host power daemon.
    text=''
    for p in ('AC','Battery','LowBattery'):
        text+=f'[{p}][Display]\nDimDisplayWhenIdle=true\nDimDisplayIdleTimeoutSec=120\nTurnOffDisplayWhenIdle=true\nTurnOffDisplayIdleTimeoutSec=300\n\n[{p}][SuspendAndShutdown]\nAutoSuspendAction=0\n\n'
    (config/'powerdevilrc').write_text(text)
    return dict(package='kde-rodin',visible=found,masked=len(masked),package_removals=0)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ephemeral-home',type=Path,required=True);parser.add_argument('--applications',type=Path,required=True)
    a=parser.parse_args()
    if a.ephemeral_home.resolve()!=Path('/home/lab') or os.environ.get('XDG_RUNTIME_DIR')!='/lab-runtime' or a.applications!=Path('/usr/share/applications'):
        parser.error('requires disposable isolated /home/lab with /lab-runtime')
    if not Path('/lab-profile-config/kde-rodin.enabled').is_file(): parser.error('not KDE-Rodin private profile')
    print(json.dumps(kit(a.ephemeral_home,a.applications),ensure_ascii=False))
if __name__=='__main__':main()
