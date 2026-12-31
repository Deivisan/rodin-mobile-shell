#!/usr/bin/env python3
"""Exercise only the dedicated GNOME virtual monitor using Mutter's intended APIs."""
import os, time, subprocess, hashlib
from pathlib import Path
import gi
gi.require_version('Gst','1.0')
from gi.repository import Gio, GLib, Gst
Gst.init(None)
assert os.getenv('WAYLAND_DISPLAY') == 'rodin-gnome-nested'
assert not Path('/dev/dri').exists()
assert not Path('/run/dbus/system_bus_socket').exists()
bus=Gio.bus_get_sync(Gio.BusType.SESSION, None)
P=Gio.DBusCallFlags.NONE
SC='org.gnome.Mutter.ScreenCast'
RD='org.gnome.Mutter.RemoteDesktop'
GL=GLib.Variant
def call(svc, path, iface, fn, sig='()', args=()):
    return bus.call_sync(svc,path,iface,fn,GL(sig,args),None,P,7000,None).unpack()
def scs(fn,sig='()',args=()):
    return call(SC,sc,SC+'.Session',fn,sig,args)
def rds(fn,sig='()',args=()):
    return call(RD,rd,RD+'.Session',fn,sig,args)
def poll(duration):
    ctx=GLib.MainContext.default()
    now=time.monotonic()
    until=now+duration
    while time.monotonic()<until:
        while ctx.pending():
            ctx.iteration(False)
        time.sleep(0.01)
def shot(name):
    poll(0.8)
    sample=sink.emit('try-pull-sample',5*Gst.SECOND)
    if sample is None:
        raise RuntimeError(f'No PipeWire frame: {name}: {pipeline.get_bus().pop_filtered(Gst.MessageType.ERROR)}')
    b=sample.get_buffer()
    data=b.extract_dup(0,b.get_size())
    assert data[:8]==b'\x89PNG\r\n\x1a\n' and len(data)>1000, (name,len(data))
    (out/f'{name}.png').write_bytes(data)
    print(f'frame={name} size_bytes={len(data)} sha256={hashlib.sha256(data).hexdigest()}',flush=True)
def tap(x,y):
    rds('NotifyTouchDown','(sudd)',(stream,0,float(x),float(y)))
    time.sleep(0.10)
    rds('NotifyTouchUp','(u)',(0,))
def swipe(x,y,x2,y2):
    rds('NotifyTouchDown','(sudd)',(stream,0,float(x),float(y)))
    for i in range(1,9):
        rds('NotifyTouchMotion','(sudd)',(stream,0,x+(x2-x)*i/8,y+(y2-y)*i/8))
        time.sleep(0.035)
    rds('NotifyTouchUp','(u)',(0,))
out=Path('/lab/frames')
out.mkdir(exist_ok=True)
state=call('org.gnome.Mutter.DisplayConfig','/org/gnome/Mutter/DisplayConfig',
           'org.gnome.Mutter.DisplayConfig','GetCurrentState')
names=[item[0][0] for item in state[1]]
if names != ['Meta-0']:
    raise RuntimeError(f'Expected a single dedicated virtual monitor: {names}')
rd,=call(RD,'/org/gnome/Mutter/RemoteDesktop',RD,'CreateSession')
sid,=call(RD,rd,'org.freedesktop.DBus.Properties','Get','(ss)',(RD+'.Session','SessionId'))
sc,=call(SC,'/org/gnome/Mutter/ScreenCast',SC,'CreateSession','(a{sv})',
         ({'remote-desktop-session-id':GL('s',sid)},))
stream,=scs('RecordMonitor','(sa{sv})',('Meta-0',{'cursor-mode':GL('u',0)}))
ids=[]
def node_ready(_c,_sender,_path,_iface,_sig,params):
    ids.append(params.unpack()[0])
sub=bus.signal_subscribe(SC,SC+'.Stream','PipeWireStreamAdded',stream,None,Gio.DBusSignalFlags.NONE,node_ready)
pipeline=None
fixtures=[]
try:
    rds('Start')
    for _ in range(34):
        if ids:
            break
        poll(0.25)
    if not ids:
        raise RuntimeError('Mutter did not publish PipeWire node')
    print(f'PipeWire stream node={ids[0]} connector=Meta-0',flush=True)
    pipeline=Gst.parse_launch(
        f'pipewiresrc path={ids[0]} keepalive-time=700 ! videorate drop-only=true max-rate=3 ! videoconvert ! '
        'pngenc ! appsink name=sink max-buffers=1 drop=true sync=false')
    sink=pipeline.get_by_name('sink')
    pipeline.set_state(Gst.State.PLAYING)
    if os.getenv('RODIN_GNOME_QA_SCENARIO') == 'focus':
        # Focused follow-up: do not repeat the two-window or home/grid acceptance.
        with open('/lab/fixture-B.log','wb') as log:
            fixtures.append(subprocess.Popen(['/usr/bin/python','/qa/gtk-fixture.py','B'],
              stdin=subprocess.DEVNULL,stdout=log,stderr=log))
        for _ in range(44):
            if Path('/lab/fixture-B-mapped').exists():
                break
            if fixtures[-1].poll() is not None:
                raise RuntimeError('Fixture B exited before GTK map')
            poll(0.25)
        else:
            raise RuntimeError('Fixture B did not reach GTK map')
        # First touch selects the app card; second focuses the maximized app field.
        tap(220,445)
        poll(1.8)
        tap(225,224)
        poll(1.8)
        shot('01-gtk-osk')
        print('B field focus:', Path('/lab/fixture-B-focus').exists(),flush=True)
        tap(44,844)
        poll(1.1)
        shot('02-gtk-after-key')
        entry=Path('/lab/fixture-B-entry')
        print('B field received synthetic screen-key a:', entry.exists() and entry.read_text() == 'a',flush=True)
        tap(225,284)
        poll(1.2)
        swipe(220,993,220,665)
        poll(0.7)
        swipe(220,993,220,370)
        poll(1.2)
        # Gear is first item on the second row in this lab's app grid.
        tap(42,476)
        poll(7.5)
        shot('03-settings-foreground')
        swipe(420,12,420,560)
        poll(1.3)
        shot('04-quick-settings')
    else:
        poll(4.0)
        shot('01-home')
        for tag in ('A','B'):
            with open(f'/lab/fixture-{tag}.log','wb') as log:
                fixtures.append(subprocess.Popen(['/usr/bin/python','/qa/gtk-fixture.py',tag],
                  stdin=subprocess.DEVNULL,stdout=log,stderr=log))
            for _ in range(40):
                if Path(f'/lab/fixture-{tag}-mapped').exists():
                    break
                if fixtures[-1].poll() is not None:
                    raise RuntimeError(f'Fixture {tag} exited before GTK map')
                poll(0.25)
            else:
                raise RuntimeError(f'Fixture {tag} did not reach GTK map')
        print('GTK mapped: A and B',flush=True)
        poll(1.4)
        shot('02-app')
        tap(200,225)
        poll(1.4)
        shot('03-text-focus')
        print('B field focus:', Path('/lab/fixture-B-focus').exists(),flush=True)
        tap(44,844)
        poll(1.2)
        entry=Path('/lab/fixture-B-entry')
        print('B field received synthetic screen-key a:', entry.exists() and entry.read_text() == 'a',flush=True)
        shot('04-after-screen-key')
        tap(225,284)
        poll(1.0)
        swipe(220,993,220,665)
        poll(1.0)
        shot('05-swipe-overview')
        swipe(220,993,220,370)
        poll(1.2)
        shot('06-app-grid')
        with open('/lab/settings-start.log','wb') as log:
            fixtures.append(subprocess.Popen(['/usr/bin/gnome-control-center','display'],
              stdin=subprocess.DEVNULL,stdout=log,stderr=log))
        poll(5.5)
        shot('07-settings-app')
        swipe(420,12,420,450)
        poll(1.0)
        shot('08-top-shade')
finally:
    for proc in fixtures:
        proc.terminate()
    if pipeline is not None:
        pipeline.set_state(Gst.State.NULL)
    bus.signal_unsubscribe(sub)
    try:
        rds('Stop')
    except GLib.Error:
        pass
