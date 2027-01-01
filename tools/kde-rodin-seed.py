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

def desktop_inventory(apps, overlay=None):
    """Resolve desktop-file IDs once, in the same order as private XDG dirs."""
    chosen={}
    for root in (overlay, apps):
        if root is None:
            continue
        for f in sorted(root.rglob('*.desktop')):
            name='-'.join(f.relative_to(root).parts)
            # Even Hidden/NoDisplay or invalid higher-priority entries shadow
            # a lower ID. Visibility/launch checks belong after resolution.
            chosen.setdefault(name,f)
    return chosen

def seed_mime_defaults(config, data, apps, found, entries=None):
    # XDG MIME Apps: user's generic/desktop-specific associations (including
    # deprecated data-dir defaults) take precedence over a first-use proposal.
    for directory in (config,data):
        if directory.is_symlink() or any(f.exists() or f.is_symlink() for f in
                [directory/'mimeapps.list',directory/'defaults.list',*directory.glob('*-mimeapps.list')]):
            return
    inventory={}
    if entries is None:
        entries=desktop_inventory(apps)
    for name,entry in entries.items():
        desktop=read_desktop(entry)
        if desktop.get('Type')!='Application' or desktop.get('Hidden','false').lower()=='true':
            continue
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
    if d.get('Type')!='Application' or d.get('Hidden','false').lower()=='true' or d.get('NoDisplay','false').lower()=='true':
        return False
    # KDE-Rodin runs with XDG_CURRENT_DESKTOP=KDE. Honor desktop entry
    # visibility and actual launch declarations at every catalog use.
    desktops=set(os.environ.get('XDG_CURRENT_DESKTOP','KDE').split(':'))
    only=set(d.get('OnlyShowIn','').split(';'))-{''}
    exclude=set(d.get('NotShowIn','').split(';'))-{''}
    return (not only or bool(desktops & only)) and not desktops & exclude and has_launch_entry(d)

def seed_folio_home(config, found, apps, entries=None):
    """Order only the real, curated desktop IDs; create no fake apps or widgets."""
    target = config/'rodin-folio-home.ini'
    if target.exists() or target.is_symlink():
        return
    # The first-use Home must not materialize a false-positive app or a hidden
    # desktop's TryExec failure even when its role matched the drawer catalog.
    if entries is None:
        entries=desktop_inventory(apps)
    desktops={name:read_desktop(p) for name,p in entries.items()}
    def usable(id, kind):
        d=desktops.get(id,{})
        return desktop_visible(d) and role(id,d)==kind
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
    # Match package IDs, not a substring/name that an unrelated viewer may share.
    if name in ('ai.opencode.desktop.dev.desktop','ai.opencode.desktop.desktop','opencode.desktop','opencode-dev.desktop'): return 'opencode'
    # Mobile Settings is OS UI, not a replaceable end-user app.
    if name=='org.kde.mobile.plasmasettings.desktop': return 'settings'
    return None

# KWin 6.8.4: ExactMatch=1, Rules::Apply=3 (not Force), NET::NormalMask=1.
# Only maximize the working area. A fullscreen rule would cover system bars.
SETTINGS_RULE_ID='b0ea4614-4317-4a05-b315-f3c4fe0c6c0b'
SETTINGS_RULE=f"""[{SETTINGS_RULE_ID}]
Description=KDE-Rodin: Mobile Settings
wmclass=org.kde.mobile.plasmasettings
wmclassmatch=1
wmclasscomplete=false
types=1
maximizevert=true
maximizevertrule=3
maximizehoriz=true
maximizehorizrule=3
decorationpolicy=none
decorationpolicyrule=3
"""

def seed_settings_window(config):
    dest=config/'kwinrulesrc'
    text=dest.read_text() if dest.is_file() else ''
    # Preserve generated rules/comments and operator choices. KWin finds groups
    # itself, except when migrating its obsolete explicit General/rules list.
    # If present, append to both lists at the lowest priority.
    lines=text.splitlines(keepends=True); group=None
    if f'[{SETTINGS_RULE_ID}]' in text.splitlines():
        return 'present'
    if '[$i]' in text:
        return 'kept-immutable-rules'
    for i,line in enumerate(lines):
        stripped=line.strip()
        if stripped.startswith('['):
            group=stripped
        elif group=='[General]':
            key,sep,val=line.rstrip('\r\n').partition('=')
            if sep and key in ('rules','Order') and SETTINGS_RULE_ID not in val.split(','):
                lines[i]=key+'='+val+(',' if val else '')+SETTINGS_RULE_ID+'\n'
    original=''.join(lines)
    dest.write_text(original+('\n' if original else '')+SETTINGS_RULE)
    return 'seeded'

def kit(home, apps, overlay=None):
    config=home/'.config'; config.mkdir(exist_ok=True)
    data=home/'.local/share/applications'; data.mkdir(parents=True,exist_ok=True)
    found={x:[] for x in ('browser','telegram','opencode','vlc','settings')}; masked=[]
    entries=desktop_inventory(apps,overlay)
    for name,f in entries.items():
        d=read_desktop(f)
        if not desktop_visible(d): continue
        kind=role(name,d)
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
        seed_folio_home(config, found, apps, entries)
    # No fictitious mail/calendar/editor. Explicit negative associations avoid
    # accidental fallback to Firefox/Vim in a desktop preseed (issue 13).
    seed_mime_defaults(config,data,apps,found,entries)
    (config/'kxkbrc').write_text('[Layout]\nUse=true\nModel=abnt2\nLayoutList=br\n')
    (config/'plasmakeyboardrc').write_text('[General]\nenabledLocales=pt_BR\npanelFillScreenWidth=true\n')
    # PowerDevil 6.8.4: exact KConfig groups, seconds, PowerButtonAction::NoAction=0.
    # Never touch login/lock/security, actual battery thresholds or host power daemon.
    text=''
    for p in ('AC','Battery','LowBattery'):
        text+=f'[{p}][Display]\nDimDisplayWhenIdle=true\nDimDisplayIdleTimeoutSec=120\nTurnOffDisplayWhenIdle=true\nTurnOffDisplayIdleTimeoutSec=300\n\n[{p}][SuspendAndShutdown]\nAutoSuspendAction=0\n\n'
    (config/'powerdevilrc').write_text(text)
    window_rule=seed_settings_window(config) if found['settings'] else 'settings-not-installed'
    return dict(package='kde-rodin',visible=found,masked=len(masked),package_removals=0,settings_window=window_rule)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ephemeral-home',type=Path,required=True);parser.add_argument('--applications',type=Path,required=True)
    a=parser.parse_args()
    if a.ephemeral_home.resolve()!=Path('/home/lab') or os.environ.get('XDG_RUNTIME_DIR')!='/lab-runtime' or a.applications!=Path('/usr/share/applications'):
        parser.error('requires disposable isolated /home/lab with /lab-runtime')
    if not Path('/lab-profile-config/kde-rodin.enabled').is_file(): parser.error('not KDE-Rodin private profile')
    # The outer launcher verified the exact optional overlay before bwrap.
    # Do not accept arbitrary inherited XDG paths or re-read the host HOME.
    dirs=os.environ.get('XDG_DATA_DIRS','/usr/share')
    overlay=None
    if dirs=='/usr/share/rodin-mobile:/usr/share':
        overlay=Path('/usr/share/rodin-mobile/applications')
        if not overlay.is_dir() or {p.name for p in overlay.iterdir()}!={'vlc.desktop'}:
            parser.error('private VLC overlay unavailable')
    elif dirs!='/usr/share':
        parser.error('unexpected private XDG data order')
    print(json.dumps(kit(a.ephemeral_home,a.applications,overlay),ensure_ascii=False))
if __name__=='__main__':main()
