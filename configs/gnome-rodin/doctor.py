#!/usr/bin/python
"""Passive readiness inventory, without D-Bus activation, SSIDs, accounts or secrets.

A name/protocol being available does not prove the hardware, lock or app works.
"""
import os, json, pathlib

def summarize(owners, paths):
    def get(names,name): return "service-present" if name in names else "not-running-or-not-visible"
    sysbus, sessionbus = owners
    return {
        'wifi':get(sysbus,'org.freedesktop.NetworkManager'),
        'bluetooth':get(sysbus,'org.bluez'),
        'battery':get(sysbus,'org.freedesktop.UPower'),
        'modem':get(sysbus,'org.freedesktop.ModemManager1'),
        'host_about':get(sysbus,'org.freedesktop.hostname1'),
        'disk_about':get(sysbus,'org.freedesktop.UDisks2'),
        'geolocation':get(sysbus,'org.freedesktop.GeoClue2'),
        'firmware':get(sysbus,'org.freedesktop.fwupd'),
        'screen_lock_gdm':get(sysbus,'org.gnome.DisplayManager'),
        'logind':get(sysbus,'org.freedesktop.login1'),
        'privacy_portal':get(sessionbus,'org.freedesktop.portal.Desktop'),
        'audio': 'socket-visible' if paths.get('pipewire') else 'no-socket-or-not-visible',
        'bluetooth_radio':'requires-device-probe',
        'microphone_capture':'not-tested', 'camera_capture':'not-tested',
        'video_acceleration':'not-tested', 'real_authentication':'not-tested'}
def main():
    from gi.repository import Gio, GLib
    def owners(kind):
        try:
            bus = Gio.bus_get_sync(kind,None)
            return set(bus.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus',
                'org.freedesktop.DBus','ListNames',None,None,Gio.DBusCallFlags.NO_AUTO_START,
                1500,None).unpack()[0])
        except GLib.Error:
            return set()
    runtime=os.environ.get('XDG_RUNTIME_DIR','')
    result=summarize((owners(Gio.BusType.SYSTEM),owners(Gio.BusType.SESSION)),
        {'pipewire':bool(runtime) and (pathlib.Path(runtime)/'pipewire-0').is_socket()})
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':main()
