"""Synthetic prerequisite checks, never an open of a device/DRM/seat."""
import json
from pathlib import Path
import runpy
import stat
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

PROFILE = Path(__file__).resolve().parents[1]
M = runpy.run_path(str(PROFILE/"catacomb-rodin"))
PKG = {"mesa-kbase-provider","rodin-libglvnd"}

class Prerequisites(unittest.TestCase):
    def test_provider_requires_real_names_and_local_path(self):
        f=M["check_provider"]
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);lib=root/"kbase";lib.mkdir();vendor=root/"vendor.json"
            elf=b"\x7fELF\x02\x01\x01"+bytes(9)+b"\x03\x00\xb7\x00"
            for name in ("libEGL_mesa.so.0","libgbm.so.1","gbm/dri_gbm.so"):
                p=lib/name;p.parent.mkdir(exist_ok=True);p.write_bytes(elf)
            vendor.write_text(json.dumps({"ICD":{"library_path":str(lib/"libEGL_mesa.so.0")}}))
            f(PKG,lib,vendor)
            for names in (set(),PKG|{"mesa"},PKG|{"llvm-libs"},{"opengl-driver","mesa"}):
                with self.assertRaises(ValueError):f(names,lib,vendor)
            (lib/"libgbm.so.1").unlink();(root/"stock.so").touch()
            (lib/"libgbm.so.1").symlink_to(root/"stock.so")
            with self.assertRaisesRegex(ValueError,"foreign or non-AArch64"):f(PKG,lib,vendor)
            (lib/"libgbm.so.1").unlink();(lib/"libgbm.so.1").write_bytes(elf)
            vendor.write_text('{"ICD":{"library_path":"libEGL_mesa.so.0"}}')
            with self.assertRaisesRegex(ValueError,"foreign EGL vendor"):f(PKG,lib,vendor)
            vendor.write_text(json.dumps({"ICD":{"library_path":str(lib/"libEGL_mesa.so.0")}}))
            (lib/"libgbm.so.1").write_bytes(elf[:-2]+b"\x3e\x00")
            with self.assertRaisesRegex(ValueError,"non-AArch64"):f(PKG,lib,vendor)

    def test_names_query_ignores_provides(self):
        args=[]
        def query(a):args.extend(a);return "rodin-libglvnd\nmesa-kbase-provider"
        self.assertEqual(M["installed_pacman_names"](query),PKG)
        self.assertEqual(args,["/usr/bin/pacman","-Qq"])

    def test_dsi_requires_matching_character_device(self):
        f=M["check_graphics_paths"]
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);drm=root/"drm";d=drm/"card0-DSI-1";d.mkdir(parents=True)
            (d/"status").write_text("connected\n");(d/"modes").write_text("1220x2712\n")
            (drm/"card0").mkdir();(drm/"card0/dev").write_text("226:0\n")
            dev=root/"dev";(dev/"dri").mkdir(parents=True);(dev/"dri/card0").touch()
            (dev/"mali0").touch()
            with self.assertRaisesRegex(ValueError,"not a character"):f(drm,dev)
            with patch.object(Path,"stat",return_value=SimpleNamespace(st_mode=stat.S_IFCHR,st_rdev=0)):
                with self.assertRaisesRegex(ValueError,"match sysfs"):
                    M["verify_device_node"](dev/"dri/card0","226:0")
            d.rename(drm/"card1-DSI-1")
            with self.assertRaisesRegex(ValueError,"historical card0"):f(drm,dev)

    def test_backend_service_is_only_presence(self):
        f=M["check_seat_presence"]
        with self.assertRaises(ValueError):f(lambda _: "inactive")
        self.assertEqual(f(lambda a:"active" if a[-1]=="seatd.service" else "inactive"),["seatd.service"])

    def test_no_pass_even_if_prerequisites_present(self):
        ad=M["admission"]
        with patch.dict(ad.__globals__,{"check_runtime":lambda:None,"check_provider":lambda _:None,
                     "installed_pacman_names":lambda:PKG,"check_graphics_paths":lambda:None,
                     "check_seat_presence":lambda:None}):
            report=ad()
        self.assertEqual(report["admission"],"PREREQUISITES_PRESENT")
        for k in ("seat_acquisition","egl_gbm_initialization","format_negotiation","dsi_scanout"):
            self.assertEqual(report[k],"NOT_TESTED")
        self.assertFalse(report["device_opened"])
        self.assertFalse(report["may_be_used_as_physical_receipt"])

    def test_process_environment_not_global(self):
        original={"LD_PRELOAD":"wrong","LD_LIBRARY_PATH":"/foreign","EGL_PLATFORM":"x11",
                  "GBM_BACKEND":"wrong","XDG_RUNTIME_DIR":"keep"}
        selected=M["mesa_environment"](original)
        self.assertEqual(selected["LD_LIBRARY_PATH"],"/opt/mesa-kbase/lib")
        self.assertEqual(selected["PANFROST_KBASE_DEVICE"],"/dev/mali0")
        self.assertEqual(selected["XDG_RUNTIME_DIR"],"keep")
        self.assertNotIn("LD_PRELOAD",selected)
        self.assertNotIn("EGL_PLATFORM",selected)
        self.assertEqual(original["LD_PRELOAD"],"wrong")

    def test_installed_preflight_on_cloud(self):
        p=subprocess.run([PROFILE/"catacomb-rodin","preflight"],text=True,capture_output=True,
                         timeout=8)
        self.assertIn(p.returncode,(0,3))
        report=json.loads(p.stdout)
        self.assertEqual(p.returncode,3 if report["admission"]=="BLOCKED" else 0)
        self.assertEqual(report["dsi_scanout"],"NOT_TESTED")
        self.assertFalse(report["may_be_used_as_physical_receipt"])
