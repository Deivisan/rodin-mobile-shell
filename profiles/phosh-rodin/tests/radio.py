#!/usr/bin/python3
"""Exercise the shipped C binding with actual GObjects; no simulated radio is advertised as HW."""
import argparse
import ctypes
from pathlib import Path
import shlex
import subprocess
import tempfile

from gi.repository import GObject

P = Path(__file__).resolve().parents[1]
PLUGINS = ('mobile-data-quick-setting', 'wifi-hotspot-quick-setting')


class Radio(GObject.Object):
    present = GObject.Property(type=bool, default=False)
    enabled = GObject.Property(type=bool, default=False)


class Tile(GObject.Object):
    visible = GObject.Property(type=bool, default=True)
    sensitive = GObject.Property(type=bool, default=False)


def exercise(include):
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / 'radio.so'
        source = '#include "rodin-radio-presence.h"\nint bind_radio(GObject *m,GObject *t){return rodin_radio_bind_presence(m,t);}'
        pkg = subprocess.check_output(['pkg-config', '--cflags', '--libs', 'gobject-2.0'], text=True)
        subprocess.run(['cc', '-std=c11', '-Wall', '-Werror', '-shared', '-fPIC', '-I', include,
                        '-xc', '-', '-o', out, *shlex.split(pkg)], input=source, text=True, check=True)
        bind = ctypes.CDLL(str(out)).bind_radio
        bind.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        bind.restype = ctypes.c_int
        ptr = ctypes.pythonapi.PyCapsule_GetPointer
        ptr.argtypes = [ctypes.py_object, ctypes.c_char_p]
        ptr.restype = ctypes.c_void_p
        addr = lambda obj: ptr(obj.__gpointer__, None)
        absent = Tile()
        assert bind(None, addr(absent)) == 0 and not absent.props.visible
        for initial in (True, False):
            radio, tile = Radio(present=initial), Tile()
            assert bind(addr(radio), addr(tile)) and tile.props.visible == initial
            for present, enabled in ((False, True), (True, False), (True, True), (False, False)):
                radio.props.enabled, radio.props.present = enabled, present
                assert tile.props.visible == present and not tile.props.sensitive


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, help='Phosh 0.59 checkout AFTER the Rodin patches')
    args = parser.parse_args()
    include = P/'data'
    if args.source:
        include = args.source/'src'
        assert (include/'rodin-radio-presence.h').read_bytes() == (P/'data/rodin-radio-presence.h').read_bytes()
        for name, manager in zip(PLUGINS, ('wwan', 'self->wifi')):
            plugin = (args.source/'plugins'/name/(name+'.c')).read_text()
            assert f'rodin_radio_bind_presence (G_OBJECT ({manager}), G_OBJECT (self))' in plugin
    exercise(include)
    print('PASS: initial/missing manager, hotplug, independent rfkill and click sensitivity (GObject, not DSI).')
