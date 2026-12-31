import io
import tarfile
import tempfile
import unittest
from pathlib import Path
from prepare import read_members, render_pkgbuild, VERSION, RELEASE, CI_ZIP_SHA, build_receipt


def archive(entries):
    b=io.BytesIO()
    with tarfile.open(fileobj=b,mode="w") as t:
        for name,kind,link,mode in entries:
            m=tarfile.TarInfo(name)
            m.type=kind
            m.linkname=link
            m.mode=mode
            if kind==tarfile.REGTYPE:
                m.size=1
                t.addfile(m,io.BytesIO(b"x"))
            else:
                t.addfile(m)
    b.seek(0)
    return b


class Gate(unittest.TestCase):
    def test_paths_and_links(self):
        valid=[("usr/lib/example.so",tarfile.REGTYPE,"",0o644),
               ("usr/lib/example.so.1",tarfile.SYMTYPE,"example.so",0o777)]
        with tarfile.open(fileobj=archive(valid)) as t:
            self.assertEqual(len(read_members(t)),2)
        bad=[
            [("etc/overwrite",tarfile.REGTYPE,"",0o644)],
            [("usr/../../escape",tarfile.REGTYPE,"",0o644)],
            [("usr/lib/link",tarfile.SYMTYPE,"/etc",0o777)],
            [("usr/lib/link",tarfile.SYMTYPE,"../../../etc",0o777)],
            [("usr/lib/link",tarfile.LNKTYPE,"usr/lib/x",0o644)],
            [("usr/bin/prog",tarfile.REGTYPE,"",0o4755)],
            [valid[0],valid[0]],
            [("usr/a",tarfile.SYMTYPE,"lib",0o777),("usr/a/new",tarfile.REGTYPE,"",0o644)],
        ]
        for rows in bad:
            with self.subTest(rows=rows),tarfile.open(fileobj=archive(rows)) as t:
                with self.assertRaises(ValueError):
                    read_members(t)

    def test_exact_zip_required_before_metadata(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            (p/"old.zip").write_bytes(b"old release")
            with self.assertRaisesRegex(ValueError,"not the exact"):
                build_receipt(p,p/"old.zip")

    def test_metadata_no_stock_fake(self):
        text=render_pkgbuild("a"*64,{"rodin-libglvnd=1.7.1-1","mesa-kbase-provider=26.3.0-1"})
        self.assertIn("pkgname=gnome-rodin-runtime",text)
        self.assertIn("pkgver="+VERSION,text)
        self.assertIn("pkgrel="+RELEASE,text)
        self.assertIn("provides=('gnome-shell' 'mutter' 'libmutter-51.so=0-64')",text)
        self.assertNotIn("replaces=",text)
        with self.assertRaises(ValueError):
            render_pkgbuild("a"*64,{"x'; malicious=1"})


if __name__=="__main__":
    unittest.main()
