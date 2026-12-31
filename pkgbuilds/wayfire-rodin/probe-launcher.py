#!/usr/bin/python3
"""Real GLib .desktop lookup/Exec dispatch. Optional --private-bus exercises D-Bus transport."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
# The actual socket/session guard is tested separately; run only the real
# app discovery & launch method in an isolated process with a fake chooser/bus.
private_bus = False


def script(p,body):
    p.write_text('#!/bin/sh\nset -eu\n'+body+'\n')
    p.chmod(0o755)


with tempfile.TemporaryDirectory(prefix='rodin-launch-') as td:
    home=Path(td)
    entries=home/'data/applications'; entries.mkdir(parents=True)
    userapps=home/'user/applications'; userapps.mkdir(parents=True)
    bins=home/'bin';bins.mkdir()
    result=home/'opened'; menulist=home/'shown'
    # Controlled chooser only; GLib parses real files, respects hidden user overrides,
    # starts the selected executable and forwards the scoped Wayland/Qt/GTK environment.
    script(bins/'fuzzel','cat > "$MENU_LIST"; printf "%s\\n" "$PICK"')
    script(bins/'rodin-check-open','printf "%s|%s|%s" "$WAYLAND_DISPLAY" "$QT_QPA_PLATFORM" "$GDK_BACKEND" > "$RESULT"')
    def desktop(name,more=''):
        return f'[Desktop Entry]\nType=Application\nName={name}\nExec={bins}/rodin-check-open\n{more}'
    (entries/'vlc.desktop').write_text(desktop('VLC fixture'))
    (entries/'firefox.desktop').write_text(desktop('Firefox fixture'))
    (userapps/'firefox.desktop').write_text(desktop('Oculto','Hidden=true\n'))
    (entries/'google-chrome.desktop').write_text(desktop('NoDisplay','NoDisplay=true\n'))
    (entries/'org.ladybird.Ladybird.desktop').write_text(desktop('Missing dep','TryExec=rodin-absent-for-this-test\n'))
    (entries/'org.telegram.desktop.desktop').write_text(desktop('Outro desktop','OnlyShowIn=GNOME;\n'))
    (entries/'outsider.desktop').write_text(desktop('Fora da lista'))
    env={**os.environ,'HOME':td,'PATH':str(bins)+':'+os.environ['PATH'],'XDG_DATA_HOME':str(home/'user'),
         'XDG_DATA_DIRS':str(home/'data'),'WAYLAND_DISPLAY':'rodin-private-fixture',
         'XDG_CURRENT_DESKTOP':'Wayfire-Rodin:Wayfire','XDG_SESSION_TYPE':'wayland',
         'QT_QPA_PLATFORM':'wayland','GDK_BACKEND':'wayland','MENU_LIST':str(menulist),'RESULT':str(result),
         'XDG_RUNTIME_DIR':td,'GSETTINGS_BACKEND':'memory','PICK':'VLC'}
    cmd=[sys.executable,'-c', 'import runpy,sys; sys.exit(runpy.run_path(sys.argv[1])["apps"]())', str(ROOT/'ui')]
    if private_bus:
        cmd=['dbus-run-session','--',*cmd]
    else:
        # No user bus or policy escalation is needed for checking discovery and
        # GLib Exec dispatch. This mode records, but does not apply, bus updates.
        env['DBUS_SESSION_BUS_ADDRESS']='unix:path='+str(home/'unoccupied-bus')
        env['BUS_LOG']=str(home/'busargs')
        script(bins/'dbus-update-activation-environment', 'printf "%s\\n" "$@" > "$BUS_LOG"')
    subprocess.run(cmd,check=True,env=env,timeout=8)
    deadline=time.monotonic()+3
    while not result.exists() and time.monotonic()<deadline:time.sleep(.02)
    assert menulist.read_text().splitlines()==['VLC'], menulist.read_text()
    assert result.read_text()=='rodin-private-fixture|wayland|wayland'
    if not private_bus:
        args=(home/'busargs').read_text().splitlines()
        assert 'WAYLAND_DISPLAY=rodin-private-fixture' in args and '--systemd' not in args
    result.unlink()
    env['PICK']='fora-da-lista'
    reject=subprocess.run(cmd,env=env,timeout=8)
    assert reject.returncode==2 and not result.exists(),reject.returncode
    (entries/'vlc.desktop').unlink()
    menulist.unlink()
    none=subprocess.run(cmd,env=env,timeout=8)
    assert none.returncode==1 and not menulist.exists() and not result.exists()
print('PASS: real GLib discovery + Exec dispatch, hidden, NoDisplay, TryExec, OnlyShowIn and outsider IDs, arbitrary choice and empty drawer; DBus transport:', 'private' if private_bus else 'fixture', '; no graphical surface.')
