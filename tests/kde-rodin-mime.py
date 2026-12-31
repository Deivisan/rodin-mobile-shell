#!/usr/bin/env python3
"""Check actual private seed with XDG/GIO resolver; app declarations are controlled fixtures."""
import argparse
import configparser
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
SEED=ROOT/'tools/kde-rodin-seed.py'

def run(kde_query=None):
    with tempfile.TemporaryDirectory() as name:
        base=Path(name);home=base/'home';home.mkdir()
        share=base/'share';apps=share/'applications';apps.mkdir(parents=True)
        profile=base/'profile';profile.mkdir();(profile/'kde-rodin.enabled').touch()
        etc=base/'etc';etc.mkdir()
        # IDs are those of the audited catalog (not executed real programs).
        fixtures={
          'firefox.desktop':('Firefox','WebBrowser','text/html;x-scheme-handler/http;x-scheme-handler/mailto;application/pdf;',''),
          'google-chrome.desktop':('Chrome','WebBrowser','text/html;x-scheme-handler/https;',''),
          'org.ladybird.Ladybird.desktop':('Ladybird','WebBrowser','x-scheme-handler/https;','/usr/bin/definitely-missing'),
          'org.telegram.desktop.desktop':('Telegram','Network','x-scheme-handler/tg;',''),
          'vlc.desktop':('VLC','AudioVideo','video/mp4;audio/mpeg;',''),
          'vim.desktop':('Vim','Utility','text/plain;text/calendar;',''),
          'org.noctalia.luciole.desktop':('Noctalia Image Annotator','Graphics','inode/directory;application/zip;image/png;',''),
          'org.kde.mobile.plasmasettings.desktop':('Settings','Settings','',''),
          'ai.opencode.desktop.dev.desktop':('OpenCode','Development','',''),
          'fake-mail.desktop':('Missing mail client','Network','x-scheme-handler/mailto;','/usr/bin/definitely-missing'),
          'dormant-browser.desktop':('Dormant','WebBrowser','text/html;',''),
        }
        for id,(display,cat,mime,tryexec) in fixtures.items():
            p=apps/id
            content=f'[Desktop Entry]\nType=Application\nName={display}\nExec=/usr/bin/true %U\nCategories={cat};\nMimeType={mime}\n'
            if tryexec:content+=f'TryExec={tryexec}\n'
            if id=='dormant-browser.desktop':content+='Hidden=true\n'
            p.write_text(content)
        prefix=['bwrap','--die-with-parent','--tmpfs','/','--ro-bind','/usr','/usr','--symlink','usr/lib','/lib',
                '--symlink','usr/lib64','/lib64','--symlink','usr/bin','/bin','--dir','/home','--bind',str(home),'/home/lab',
                '--dir','/lab-runtime','--ro-bind',str(profile),'/lab-profile-config','--ro-bind',str(apps),'/usr/share/applications',
                '--ro-bind',str(SEED),'/seed.py','--clearenv','--setenv','HOME','/home/lab',
                '--setenv','XDG_RUNTIME_DIR','/lab-runtime','--','/usr/bin/python3','/seed.py',
                '--ephemeral-home','/home/lab','--applications','/usr/share/applications']
        receipt=json.loads(subprocess.check_output(prefix,text=True));assert receipt['package_removals']==0
        config=home/'.config';data=home/'.local/share';pref=config/'mimeapps.list'
        cfg=configparser.ConfigParser();cfg.read(pref)
        default=dict(cfg['Default Applications']);remove=dict(cfg['Removed Associations'])
        assert default=={'text/html':'firefox.desktop;google-chrome.desktop;',
                         'x-scheme-handler/http':'firefox.desktop;','x-scheme-handler/https':'google-chrome.desktop;',
                         'application/pdf':'firefox.desktop;','video/mp4':'vlc.desktop;','audio/mpeg':'vlc.desktop;',
                         'x-scheme-handler/tg':'org.telegram.desktop.desktop;'}
        assert remove['x-scheme-handler/mailto']=='firefox.desktop;'
        assert remove['text/calendar']==remove['text/plain']=='vim.desktop;'
        assert remove['application/zip']==remove['inode/directory']==remove['image/png']=='org.noctalia.luciole.desktop;'
        assert all(x in fixtures for section in (default,remove) for v in section.values() for x in v.split(';') if x)
        # Exact resolver behavior: only our fixture apps and MIME data, no host
        # application registry or private user's configuration.
        (share/'mime').symlink_to('/usr/share/mime',target_is_directory=True)
        for dir in (apps,data/'applications'):
            subprocess.run(['update-desktop-database',str(dir)],check=True,capture_output=True)
        env={**os.environ,'HOME':str(home),'XDG_CONFIG_HOME':str(config),'XDG_CONFIG_DIRS':str(etc),
             'XDG_DATA_HOME':str(data),'XDG_DATA_DIRS':str(share),'XDG_CACHE_HOME':str(base/'cache'),
             'XDG_CURRENT_DESKTOP':'KDE','KDE_SESSION_VERSION':'6','LC_ALL':'C.UTF-8'}
        env.pop("DBUS_SESSION_BUS_ADDRESS",None)
        def resolver(mime):
            p=subprocess.run(['gio','mime',mime],env=env,capture_output=True,text=True,check=True)
            return p.stdout
        for mime,provider in [('text/html','firefox.desktop'),('x-scheme-handler/http','firefox.desktop'),
                              ('x-scheme-handler/https','google-chrome.desktop'),('video/mp4','vlc.desktop'),
                              ('audio/mpeg','vlc.desktop'),('x-scheme-handler/tg','org.telegram.desktop.desktop')]:
            assert f'Default application for “{mime}”: {provider}' in resolver(mime) or f': {provider}' in resolver(mime),resolver(mime)
        for mime in ('x-scheme-handler/mailto','text/calendar','text/plain','inode/directory','application/zip','image/png'):
            res=resolver(mime)
            assert 'No default applications' in res,res
        # Real KApplicationTrader, when the tiny development-host helper has
        # been compiled. No Plasma shell and no application launch.
        wanted={**{m:v.split(';')[0] for m,v in default.items()},
                **{m:'' for m in remove},'video/webm':''}
        if kde_query is not None:
            menu=etc/'menus';menu.mkdir()
            (menu/'applications.menu').write_text('<Menu><Name>Applications</Name><DefaultAppDirs/><Include><All/></Include></Menu>')
            subprocess.run(['kbuildsycoca6','--noincremental'],env=env,check=True,capture_output=True,text=True)
            out=subprocess.check_output([str(kde_query),*wanted],env=env,text=True)
            resolved=dict(line.split('=',1) for line in out.splitlines())
            assert resolved==wanted,resolved
            print('PASS real KApplicationTrader/KSycoca preferredService: '+json.dumps(resolved,sort_keys=True))
        # Some xdg-utils releases fall back to the mimeinfo.cache for KDE 6
        # and ignore Removed Associations/TryExec; report, don't call this pass.
        generic={}
        for mime in ['x-scheme-handler/https','video/webm',*remove]:
            p=subprocess.run(['xdg-mime','query','default',mime],env=env,capture_output=True,text=True)
            generic[mime]=p.stdout.strip()
        print('xdg-mime advisory (cache fallback may differ): '+json.dumps(generic,sort_keys=True))
        # Existing explicit file, however incomplete, is not a first-use case.
        custom=b'# keep user selection\n[Default Applications]\ntext/plain=vim.desktop;\n'
        pref.write_bytes(custom)
        subprocess.check_output(prefix,text=True);assert pref.read_bytes()==custom
        pref.unlink();desktop_pref=config/'kde-mimeapps.list';desktop_pref.write_bytes(custom)
        subprocess.check_output(prefix,text=True);assert not pref.exists() and desktop_pref.read_bytes()==custom
        desktop_pref.unlink();legacy=data/'applications/mimeapps.list';legacy.write_bytes(custom)
        subprocess.check_output(prefix,text=True);assert not pref.exists() and legacy.read_bytes()==custom
        print('PASS real seed & GIO: MIME declared only, missing TryExec skipped, web fallback, VLC video/audio, Telegram URI, audit defaults absent, no fabricated handlers; explicit generic/desktop/legacy files preserved byte-for-byte.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--kde-query',type=Path)
    a=p.parse_args();run(a.kde_query.resolve() if a.kde_query else None)
