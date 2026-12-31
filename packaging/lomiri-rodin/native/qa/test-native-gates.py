#!/usr/bin/env python3
import importlib.util
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

root=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("check",root/"check.py")
gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
spec=importlib.util.spec_from_file_location("prepare",root/"prepare-sources.py")
prepare=importlib.util.module_from_spec(spec);spec.loader.exec_module(prepare)

spec=importlib.util.spec_from_file_location("elf_audit",root/"cross-deviceinfo/elf-audit.py")
elf=importlib.util.module_from_spec(spec);spec.loader.exec_module(elf)

class Gate(unittest.TestCase):
    def test_seed_exact_versions(self):
        seed={n:r["version"] for n,r in gate.LOCK["seed"].items()}
        self.assertEqual(gate.seed_errors(seed,"mir"),[])
        self.assertEqual(gate.seed_errors(seed,"qtmir"),[])
        seed["glibc"]="older"
        self.assertIn("glibc",gate.seed_errors(seed,"mir")[0])
    def test_no_glibc_or_graphics_upgrade(self):
        build={n:r["version"] for n,r in gate.LOCK["seed"].items()}
        host={**build,"mesa-kbase-provider":"1","rodin-libglvnd":"1"}
        host.pop("mesa");host.pop("llvm-libs")
        self.assertEqual(gate.abi_errors(build,host,"qtmir"),[])
        host.update(glibc="other",mesa="stock")
        split = dict(host, glibc=build["glibc"], **{"libstdc++":"other"})
        split.pop("mesa")
        self.assertIn("libstdc++", gate.abi_errors(build,split,"qtmir")[0])
        self.assertEqual(len(gate.abi_errors(build,host,"qtmir")),2)
        host.pop("rodin-libglvnd")
        self.assertEqual(len(gate.abi_errors(build,host,"qtmir")),3)
    def test_protected_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);p=d/"opt/lomiri-rodin/lib";p.mkdir(parents=True)
            (p/"libdeviceinfo.so.0").write_text("fixture")
            (p/"libdeviceinfo.so").symlink_to("libdeviceinfo.so.0")
            self.assertEqual(gate.stage_errors(d),[])
            for n in ["libc.so.6","libEGL_mesa.so.0","libgbm.so.1","libstdc++.so.6","foo_dri.so","libLLVM.so.23","foo.service"]:
                (p/n).write_text("fixture")
            (p/"escape").symlink_to("../../../../etc/passwd")
            (d/"outside").touch()
            self.assertEqual(len(gate.stage_errors(d)),9)
    def test_runpath_only_for_exact_pinned_sysroot_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"sys"
            lib=root/"usr/lib/libproxy.so"
            lib.parent.mkdir(parents=True)
            lib.write_bytes(b"known")
            content=" 0x000000000000001d (RUNPATH) Library runpath: [/usr/lib/libproxy]"
            key="usr/lib/libproxy.so"
            pins={key:{"sha256":hashlib.sha256(b"known").hexdigest(),"runpath":"/usr/lib/libproxy"}}
            with patch.object(elf,"readelf",return_value=content):
                with self.assertRaises(ValueError):elf.needs(lib,root)
                self.assertEqual(elf.needs(lib,root,pins),([], [root/"usr/lib/libproxy"]))
                outside=Path(tmp)/"private.so"
                outside.write_bytes(b"known")
                with self.assertRaises(ValueError):elf.needs(outside,root,pins)
                lib.write_bytes(b"modified")
                with self.assertRaises(ValueError):elf.needs(lib,root,pins)
            with patch.object(elf,"readelf",return_value=content.replace("RUNPATH","RPATH")):
                with self.assertRaises(ValueError):elf.needs(lib,root,pins)

    def test_source_digest_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"source.tar"
            p.write_bytes(b"busted")
            self.assertFalse(prepare.checked(p,{"bytes":6,"sha256":"0"*64}))
    def test_seed_documents_qt5_mesa_dependency(self):
        self.assertIn("mesa",gate.LOCK["seed"]["qt5-base"]["depends"])
        self.assertIn("qt5-sensors",gate.LOCK["absent_exact_names"])
        self.assertIn("qtmir",gate.LOCK["absent_exact_names"])

unittest.main()
