#!/usr/bin/env python3
"""Optional real Sway/IPC smoke: ordinary isolated user, no DRM, input, DBus or daemon."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time

os.umask(0o077)
with tempfile.TemporaryDirectory() as d:
    base = Path(d)
    env = dict(os.environ, HOME=d, XDG_RUNTIME_DIR=d, XDG_CONFIG_HOME=d,
               WLR_BACKENDS='headless', WLR_HEADLESS_OUTPUTS='1', WLR_RENDERER='pixman',
               WLR_LIBINPUT_NO_DEVICES='1', XDG_CONFIG_DIRS=d)
    for key in ('DISPLAY', 'WAYLAND_DISPLAY', 'SWAYSOCK', 'I3SOCK', 'DBUS_SESSION_BUS_ADDRESS'):
        env.pop(key, None)
    cfg = base/'config'
    # Only the compositor/parser: don't start a bar, background helper or Sxmo's services.
    cfg.write_text('xwayland disable\nbar {\n id rodin_test\n swaybar_command /bin/true\n}\n')
    with (base/'log').open('w') as log:
        proc = subprocess.Popen(['sway','-c',str(cfg)],env=env,stdout=log,stderr=log,start_new_session=True)
        try:
            deadline=time.monotonic()+6
            while time.monotonic()<deadline:
                if proc.poll() is not None:
                    raise RuntimeError((base/'log').read_text()[-700:])
                sockets=list(base.glob('sway-ipc.*.sock'))
                if sockets: break
                time.sleep(.05)
            else: raise TimeoutError('Sway IPC not ready')
            env['SWAYSOCK']=str(sockets[0])
            def ipc(*args):
                return json.loads(subprocess.check_output(['swaymsg','-r',*args],env=env,timeout=2))
            outs=ipc('-t','get_outputs')
            assert len(outs)==1 and outs[0]['name'].startswith('HEADLESS-')
            # Application's real command builder must reject VKMS/headless.
            wrapped=dict(env,SXMO_SWAY_SCALE='3')
            overlay=Path(sys.argv[1]).resolve()/'usr/lib/sxmo-rodin/rodin-sxmo-map-panel'
            p=subprocess.run([str(overlay)],env=wrapped,capture_output=True,timeout=2)
            assert p.returncode and b'no unique native' in p.stderr, p.stderr
            # Same bar commands on a known headless bar; inspect real parser state.
            args=[('position','bottom'),('height','44'),('colors','background','#11212e'),('colors','statusline','#d0efff')]
            for words in args:
                assert all(x['success'] for x in ipc('--','bar','rodin_test',*words)),words
            result=ipc('-t','get_bar_config','rodin_test')
            assert result['position']=='bottom' and result['bar_height']==44,result
            assert result['colors']['background'].lower().startswith('#11212e') and result['colors']['statusline'].lower().startswith('#d0efff')
            print('PASS Sway headless: physical guard rejected headless; bottom/44/colors IPC and bar readback passed (no phone or Sxmo service).')
        finally:
            if proc.poll() is None: os.killpg(proc.pid,signal.SIGTERM)
            try: proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGKILL)
                proc.wait(timeout=2)
