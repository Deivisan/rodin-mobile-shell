#!/usr/bin/env python3
import hashlib
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
from assemble import assemble


class Assembly(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cache = Path(self.tmp.name) / "cache"
        self.cache.mkdir()
        self.dest = Path(self.tmp.name) / "dest"
        self.dest.mkdir()

    def archive(self, name, members):
        path = self.cache / name
        with tarfile.open(path, "w:gz") as f:
            for entry, value in members:
                info=tarfile.TarInfo(entry)
                if isinstance(value, bytes):
                    info.size=len(value)
                    f.addfile(info, io.BytesIO(value))
                else:
                    info.type=tarfile.SYMTYPE
                    info.linkname=value
                    f.addfile(info)
        return {"provider":name,"archive":name,"bytes":path.stat().st_size,
                "sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"prefix":"opt/lomiri-rodin"}

    def test_real_file_and_relative_link(self):
        base="opt/lomiri-rodin/lib/"
        r=self.archive("one.tgz",[(base+"libone.so.1",b"elf-fixture"),(base+"libone.so","libone.so.1")])
        result=assemble(self.cache,self.dest,[r])
        self.assertEqual(result["files"],2)
        self.assertEqual((self.dest/base/"libone.so").read_bytes(),b"elf-fixture")

    def test_collision_never_overwrites(self):
        path="opt/lomiri-rodin/lib/libdup.so"
        a=self.archive("one.tgz",[(path,b"one")])
        b=self.archive("two.tgz",[(path,b"two")])
        with self.assertRaises(ValueError):assemble(self.cache,self.dest,[a,b])
        self.assertEqual((self.dest/path).read_bytes(),b"one")

    def test_corrupt_pin(self):
        r=self.archive("one.tgz",[("opt/lomiri-rodin/lib/one",b"x")])
        r["sha256"]="0"*64
        with self.assertRaises(ValueError):assemble(self.cache,self.dest,[r])

    def test_traversal(self):
        r=self.archive("one.tgz",[("opt/lomiri-rodin/../outside",b"x")])
        with self.assertRaises(ValueError):assemble(self.cache,self.dest,[r])

    def test_symlink_escape(self):
        r=self.archive("one.tgz",[("opt/lomiri-rodin/lib/bad","../../../../etc/passwd")])
        with self.assertRaises(ValueError):assemble(self.cache,self.dest,[r])

    def test_symlink_parent(self):
        base="opt/lomiri-rodin/"
        r=self.archive("one.tgz",[(base+"lib/one",b"x"),(base+"alias","lib"),(base+"alias/two",b"y")])
        with self.assertRaises(ValueError):assemble(self.cache,self.dest,[r])


if __name__ == "__main__":
    unittest.main()
