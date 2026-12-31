#!/usr/bin/env python3
"""Seed ONLY a disposable KDE-Rodin HOME, never /etc, /usr, accounts or packages."""
from pathlib import Path
import argparse, configparser, json, os, re, shlex, shutil

def ini():
    c=configparser.ConfigParser(interpolation=None,strict=False,delimiters=('=',)); c.optionxform=str;return c

def mime_claims(desktop):
    return {m for m in desktop.get('MimeType','').split(';')
            if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.+_-]*/[A-Za-z0-9][A-Za-z0-9.+_-]*',m)}

def has_launch_entry(desktop):
    """Check the real TryExec/Exec entry, not the display name; never launch."""
    trial=desktop.get('TryExec','')
    if trial and not shutil.which(trial):
        return False
    if desktop.get('DBusActivatable','').lower()=='true':
        return True
    try:
        command=shlex.split(desktop.get('Exec',''))
    except ValueError:
        return False
    return bool(command and shutil.which(command[0]))

def seed_mime_defaults(config, data, apps, found):
    # XDG MIME Apps: user's generic/desktop-specific associations (including
    # deprecated data-dir defaults) take precedence over a first-use proposal.
    for directory in (config,data):
        if directory.is_symlink() or any(f.exists() or f.is_symlink() for f in
                [directory/'mimeapps.list',directory/'defaults.list',*directory.glob('*-mimeapps.list')]):
            return
    inventory={}
    for entry in sorted(apps.rglob('*.desktop')):
        desktop=read_desktop(entry)
        if desktop.get('Type')!='Application' or desktop.get('Hidden','false').lower()=='true':
            continue
        name='-'.join(entry.relative_to(apps).parts)
        if not re.fullmatch(r'[A-Za-z0-9_.+-]+\.desktop',name):
            continue
        inventory[name]=(desktop,mime_claims(desktop))

    def eligible(ids, mime):
        return [id for id in ids if id in inventory and mime in inventory[id][1]
                and desktop_visible(inventory[id][0]) and has_launch_entry(inventory[id][0])]
    pref=ini(); pref['Default Applications']={};pref['Removed Associations']={}
    browser_ids=sorted(found['browser'],key=lambda id: (id.lower()!='firefox.desktop',id))
    mime_types=('text/html','application/xhtml+xml','x-scheme-handler/http','x-scheme-handler/https','application/pdf')
    for mime in mime_types:
        providers=eligible(browser_ids,mime)
        if providers: pref['Default Applications'][mime]=';'.join(providers)+';'
    media_types=sorted({mime for id in found['vlc'] if id in inventory for mime in inventory[id][1]
                        if mime.startswith(('video/','audio/')) or mime in
                        ('application/ogg','application/x-mpegurl','application/vnd.apple.mpegurl')})
    for mime in media_types:
        providers=eligible(found['vlc'],mime)
        if providers: pref['Default Applications'][mime]=';'.join(providers)+';'
    telegram=eligible(found['telegram'],'x-scheme-handler/tg')
    if telegram: pref['Default Applications']['x-scheme-handler/tg']=';'.join(telegram)+';'

    # Remove only MIME claims of the demonstrably unsuitable audit providers,
    # not arbitrary hidden applications or their Exec/DBus activation.
    deny={}
    for id,(desktop,claims) in inventory.items():
        name=id.casefold()
        if id in browser_ids and 'x-scheme-handler/mailto' in claims:
            deny.setdefault('x-scheme-handler/mailto',[]).append(id)
        if name in ('vim.desktop','gvim.desktop','org.vim.vim.desktop'):
            for mime in ('text/calendar','text/plain'):
                if mime in claims: deny.setdefault(mime,[]).append(id)
        if 'luciole' in name or desktop.get('Name','').casefold()=='noctalia image annotator':
            for mime in claims:
                if mime.startswith('image/') or mime in ('inode/directory','application/zip','application/x-tar','application/x-compressed-tar','application/x-7z-compressed'):
                    deny.setdefault(mime,[]).append(id)
    for mime,ids in sorted(deny.items()):
        pref['Removed Associations'][mime]=';'.join(sorted(ids))+';'
    # Keep an explicit first-use file even if there are no supported providers.
    # Exclusive creation avoids replacing a preference written concurrently.
    try:
        with (config/'mimeapps.list').open('x') as f:
            pref.write(f,space_around_delimiters=False)
    except FileExistsError:
        return

def read_desktop(f):
    c=ini()
    try:
        c.read(f,encoding='utf-8')
        return dict(c['Desktop Entry'])
    except (UnicodeError,KeyError,configparser.Error):
        return {}

def desktop_visible(d):
    return d.get('Type')=='Application' and d.get('Hidden','false').lower()!='true' and d.get('NoDisplay','false').lower()!='true'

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
    # No fictitious mail/calendar/editor. Explicit negative associations avoid
    # accidental fallback to Firefox/Vim in a desktop preseed (issue 13).
    seed_mime_defaults(config,data,apps,found)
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
