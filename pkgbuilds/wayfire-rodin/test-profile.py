#!/usr/bin/env python3
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import socket
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

here = Path(__file__).resolve().parent


def load(name):
    loader = importlib.machinery.SourceFileLoader(name, str(here/name))
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


profile, ui = load("wayfire-rodin"), load("ui")
CONTRACT = Path(sys.argv.pop(1)) if len(sys.argv) > 1 else None


class Test(unittest.TestCase):
    def setup_native(self):
        if CONTRACT is None:
            self.skipTest("canonical source fixture not supplied")
        sys.path.insert(0, str(CONTRACT))
        import test_export
        f = test_export.TestExport()
        f.setUp()
        self.addCleanup(f.doCleanups)
        f.put("sys/class/drm/card0-DSI-1/status", "connected")
        f.put("sys/class/drm/card0-DSI-1/modes", "1220x2712\n")
        return f

    def test_canonical_and_topology(self):
        f=self.setup_native()
        r=profile.identity(f.root, CONTRACT)
        self.assertIsNotNone(r)
        self.assertEqual(profile.native_panel(r, f.root/"sys/class/drm"), "DSI-1")
        f.put("sys/class/drm/card1-HDMI-A-1/status", "connected")
        self.assertIsNone(profile.native_panel(r, f.root/"sys/class/drm"))
        f.put("sys/class/drm/card1-HDMI-A-1/status", "disconnected")
        f.put("sys/class/drm/card0-DSI-1/modes", "1220x2712\n1080x2400\n")
        self.assertIsNone(profile.native_panel(r, f.root/"sys/class/drm"))
        f.put("run/rodin-boot-tag","wrong")
        self.assertIsNone(profile.identity(f.root, CONTRACT))

    def test_native_session_proof(self):
        f=self.setup_native()
        with tempfile.TemporaryDirectory() as rd:
            env={"XDG_RUNTIME_DIR":rd, "WLR_DRM_DEVICES":"/wrong"}
            rt,out,clean=profile.prepare([],env,f.root,CONTRACT,seat=lambda e:True)
            self.assertEqual(out,"DSI-1")
            self.assertNotIn("WLR_DRM_DEVICES",clean)
            with self.assertRaises(ValueError):
                profile.prepare([],env,f.root,CONTRACT,seat=lambda e:False)

    def test_nested_isolation(self):
        with tempfile.TemporaryDirectory() as rd:
            env={"XDG_RUNTIME_DIR": rd, "WAYLAND_DISPLAY":"wayland-parent", "WAYFIRE_SOCKET":"/parent",
                 "WAYFIRE_DEFAULT_CONFIG_BACKEND":"bad", "WLR_BACKENDS":"drm", "DISPLAY":":0"}
            rt,out,clean=profile.prepare(["--nested"],env)
            self.assertIsNone(out)
            self.assertEqual(clean["WLR_BACKENDS"],"wayland")
            self.assertNotIn("WAYFIRE_SOCKET",clean)
            self.assertNotIn("WAYFIRE_DEFAULT_CONFIG_BACKEND",clean)
            self.assertNotIn("DISPLAY",clean)
            with self.assertRaises(ValueError):
                profile.prepare([],env)
            with self.assertRaises(ValueError):
                profile.prepare(["--nested"],{"XDG_RUNTIME_DIR":rd})

    def test_ipc_guard_and_frames(self):
        # The laboratory denies AF_UNIX creation; test the exact protocol
        # parser with transport injected, not a compositor/runtime proof.
        with tempfile.TemporaryDirectory() as rd:
            private=Path(rd)/"wayfire-rodin-fixture"
            private.mkdir(mode=0o700)
            sock=private/"ipc.sock"
            sock.write_text("not a socket")
            env={"XDG_RUNTIME_DIR":rd, "WAYLAND_DISPLAY":"fixture",
                 "DBUS_SESSION_BUS_ADDRESS":"unix:path=/fixture","XDG_CURRENT_DESKTOP":"Wayfire-Rodin:Wayfire",
                 "_WAYFIRE_SOCKET":str(sock),"WAYFIRE_SOCKET":str(sock)}
            self.assertIsNone(ui.session_socket(env))
            self.assertIsNone(ui.session_socket({**env,"WAYFIRE_SOCKET":"/not-own"}))
        class Transport:
            def __init__(self,reply):
                self.buf=struct.pack("<I",len(reply))+reply
            def __enter__(self): return self
            def __exit__(self,*exc): pass
            def settimeout(self,n): self.timeout=n
            def connect(self,path): self.path=path
            def sendall(self,data): self.sent=data
            def recv(self,n):
                take=min(n,2)
                data,self.buf=self.buf[:take],self.buf[take:]
                return data
        conn=Transport(b'{"result":"ok"}')
        with patch.object(ui.socket,"socket",return_value=conn) as build:
            self.assertEqual(ui.action("/fixture","command/register-binding"),2)
            build.assert_not_called()
            self.assertEqual(ui.action("/fixture","windows"),0)
        size=struct.unpack("<I",conn.sent[:4])[0]
        self.assertEqual(size,len(conn.sent[4:]))
        self.assertEqual(json.loads(conn.sent[4:]),{"method":"scale/toggle_all","data":{}})
        with patch.object(ui.socket,"socket",return_value=Transport(b'{"error":"missing"}')):
            self.assertEqual(ui.action("/fixture","spaces"),1)

    def test_osk_truth(self):
        with patch.object(ui,"osk_visible",return_value=None), patch.object(ui.subprocess,"run") as run:
            self.assertEqual(ui.osk(True),1);run.assert_not_called()
        with patch.object(ui,"osk_visible",return_value=True), patch.object(ui.subprocess,"run") as run:
            run.return_value.returncode=0
            self.assertEqual(ui.osk(True),0)
            self.assertEqual(run.call_args.args[0][-1],"false")

    def test_visual_contract(self):
        bars=json.loads((here/"waybar.json").read_text())
        self.assertEqual(bars[0]["modules-center"],[])
        self.assertGreaterEqual(bars[0]["height"], 33)
        self.assertGreaterEqual(bars[1]["height"], 44)
        self.assertEqual(len(bars[1]["modules-center"]),4)

if __name__=="__main__":
    unittest.main()
