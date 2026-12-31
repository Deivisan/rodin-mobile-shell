#!/usr/bin/env python3
"""Offline hostile-call fixture, never uses the host's NetworkManager bus."""
import select
import pathlib
import subprocess
import sys
import tempfile
import time
import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

NAME='org.freedesktop.NetworkManager'
BASE='/org/freedesktop/NetworkManager'
PROP='org.freedesktop.DBus.Properties'

if len(sys.argv)==3 and sys.argv[1]=='--service':
    DBusGMainLoop(set_as_default=True)
    bus = dbus.bus.BusConnection(sys.argv[2]); name = dbus.service.BusName(NAME,bus)
    class Object(dbus.service.Object):
        @dbus.service.method(PROP, in_signature='ss', out_signature='v')
        def Get(self, iface, prop): return dbus.UInt32(70)
        @dbus.service.method(PROP, in_signature='s', out_signature='a{sv}')
        def GetAll(self, iface): return {'State':dbus.UInt32(70)}
        @dbus.service.method(PROP, in_signature='ssv', out_signature='')
        def Set(self,iface,prop,value): print('UNEXPECTED_MUTATION',flush=True)
        @dbus.service.method(NAME, in_signature='', out_signature='ao')
        def GetDevices(self): return [dbus.ObjectPath(BASE+'/Devices/1')]
        @dbus.service.method(NAME, in_signature='', out_signature='')
        def ActivateConnection(self): print('UNEXPECTED_MUTATION',flush=True)
        @dbus.service.method(NAME+'.Settings.Connection', in_signature='', out_signature='a{sa{sv}}')
        def GetSettings(self): return {'connection': {'type':'802-11-wireless'}}
        @dbus.service.method(NAME+'.Settings.Connection', in_signature='s', out_signature='a{sa{sv}}')
        def GetSecrets(self,setting): print('UNEXPECTED_SECRET',flush=True); return {}
        @dbus.service.method(NAME+'.Device.Wireless', in_signature='a{sv}', out_signature='')
        def RequestScan(self,options): print('UNEXPECTED_SCAN',flush=True)
    objects=[Object(name, path) for path in (BASE, BASE+'/Devices/1',BASE+'/Settings',BASE+'/Settings/1',BASE+'/Settings/2',BASE+'/ActiveConnection/1')]
    print('READY',flush=True); GLib.MainLoop().run(); sys.exit(0)

root=pathlib.Path(__file__).resolve().parents[1]
script=root/'tools/plasma-nm-readonly-proxy.sh'
with tempfile.TemporaryDirectory(prefix='rodin-nm-proxy-test-') as tmp:
    daemon=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1'],stdout=subprocess.PIPE,text=True)
    service=proxy=None
    try:
        assert select.select([daemon.stdout],[],[],3)[0], 'fixture bus startup timeout'
        address=daemon.stdout.readline().strip()
        assert address.startswith('unix:')
        service=subprocess.Popen([sys.executable,__file__,'--service',address],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        assert select.select([service.stdout],[],[],3)[0], 'fixture service startup timeout'
        assert service.stdout.readline().strip()=='READY', 'fixture service failed'
        socket=pathlib.Path(tmp)/'proxy'; proxy=subprocess.Popen([str(script),'/usr/bin/xdg-dbus-proxy',address,str(socket),BASE+'/Settings/1'])
        for _ in range(100):
            if socket.exists(): break
            time.sleep(.02)
        assert socket.exists()
        client=dbus.bus.BusConnection('unix:path='+str(socket))
        def method(path,iface,name,*args):
            return client.call_blocking(NAME,path,iface,name,None,args,timeout=3)
        assert int(method(BASE,PROP,'Get',NAME,'State'))==70
        assert int(method(BASE+'/Devices/1',PROP,'GetAll',NAME+'.Device')['State'])==70
        assert len(method(BASE,NAME,'GetDevices'))==1
        assert method(BASE+'/Settings/1',NAME+'.Settings.Connection','GetSettings')['connection']['type']=='802-11-wireless'
        assert int(method(BASE+'/ActiveConnection/1',PROP,'Get',NAME+'.Connection.Active','State'))==70
        blocked=[(BASE,PROP,'Set',NAME,'WirelessEnabled',dbus.Boolean(False)),(BASE,NAME,'ActivateConnection'),(BASE+'/Settings/2',PROP,'GetAll',NAME+'.Settings.Connection'),(BASE+'/Settings/2',NAME+'.Settings.Connection','GetSettings'),(BASE+'/Settings/1',NAME+'.Settings.Connection','GetSecrets','wifi-security'),(BASE+'/Devices/1',NAME+'.Device.Wireless','RequestScan',dbus.Dictionary({},signature='sv'))]
        for path,iface,member,*args in blocked:
            try: method(path,iface,member,*args)
            except dbus.DBusException as e: assert 'AccessDenied' in e.get_dbus_name(), f'{member}: {e}'
            else: raise AssertionError(f'{member}: proxy permitted hostile request')
        try: client.call_blocking('org.freedesktop.UPower','/org/freedesktop/UPower',PROP,'Get',None,('org.freedesktop.UPower','OnBattery'),timeout=3)
        except dbus.DBusException: pass
        else: raise AssertionError('unrelated bus service visible')
        print('PASS: five state/profile queries + six method/path denials + unrelated service denied; private fixture only')
    finally:
        if proxy is not None:
            proxy.terminate(); proxy.wait(timeout=3)
        out=''
        if service is not None:
            service.terminate(); out,err=service.communicate(timeout=3)
        daemon.terminate(); daemon.wait(timeout=3)
        assert 'UNEXPECTED' not in out, out
