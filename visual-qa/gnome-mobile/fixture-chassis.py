#!/usr/bin/env python3
"""Only on the private QA bus: report the geometry fixture as a handheld."""
from pathlib import Path
import os
from gi.repository import Gio, GLib

assert os.environ.get("DBUS_SYSTEM_BUS_ADDRESS") == "unix:path=/run/rodin-gnome-system-bus"
assert not Path('/run/dbus/system_bus_socket').exists()
conn=Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
xml='<node><interface name="org.freedesktop.hostname1"><property name="Chassis" type="s" access="read"/></interface></node>'
info=Gio.DBusNodeInfo.new_for_xml(xml).interfaces[0]
def get_property(conn, sender, obj, iface, property):
    if property == 'Chassis':
        return GLib.Variant('s','handset')
    return None
conn.register_object('/org/freedesktop/hostname1',info,None,get_property,None)
ret=conn.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus',
                   'RequestName',GLib.Variant('(su)',('org.freedesktop.hostname1',4)),
                   None,Gio.DBusCallFlags.NONE,3000,None)
assert ret.unpack() == (1,)
GLib.MainLoop().run()
