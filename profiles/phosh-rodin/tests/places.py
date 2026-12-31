#!/usr/bin/python3
"""Execute the packaged Phosh places entry point under isolated user homes."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
DEFAULT_ENTRY = HERE.parent / "bin/places.py"


class Places(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name) / "home"
        self.conf = self.home / "cfg"
        self.conf.mkdir(parents=True)
        self.bm = self.conf / "gtk-3.0/bookmarks"
        self.dirs = self.conf / "user-dirs.dirs"
        self.defaults = Path(t.name) / "xdg"
        self.defaults.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), XDG_CONFIG_HOME=str(self.conf),
                        XDG_CONFIG_DIRS=str(self.defaults), LC_ALL="C", LANGUAGE="",
                        PYTHONDONTWRITEBYTECODE="1")

    def run_entry(self):
        subprocess.run([os.environ.get("PHOSH_PLACES_TEST_ENTRY", DEFAULT_ENTRY)],
                       env=self.env, check=True, timeout=8)

    def test_custom_existing_map(self):
        custom = self.home / "Meus Dóc #1"
        custom.mkdir()
        # A path with spaces/UTF-8/# must be one URI; DOWNLOAD aliases it.
        # Missing PICTURES must not be recreated or displayed.
        config = 'XDG_DOCUMENTS_DIR="$HOME/Meus Dóc #1"\nXDG_DOWNLOAD_DIR="$HOME/Meus Dóc #1"\nXDG_PICTURES_DIR="$HOME/sumiu"\n'
        self.dirs.write_text(config)
        self.run_entry()
        self.assertEqual(self.bm.read_text().splitlines(), [custom.as_uri()])
        self.assertEqual(self.dirs.read_text(), config)
        self.assertFalse((self.home / "sumiu").exists())
        inode = self.bm.stat().st_ino
        self.run_entry()
        self.assertEqual(self.bm.stat().st_ino, inode)

    def test_no_empty_or_home_alias(self):
        (self.home / "alias").symlink_to(self.home, target_is_directory=True)
        self.dirs.write_text('XDG_DOCUMENTS_DIR="$HOME/"\nXDG_DOWNLOAD_DIR="$HOME/alias"\n')
        self.run_entry()
        self.assertFalse(self.bm.exists())

    def test_bookmarks_are_user_owned_even_if_empty(self):
        self.bm.parent.mkdir()
        for original in (b"", b"file:///mnt/externo Clube\n"):
            with self.subTest(original=original):
                self.bm.write_bytes(original)
                self.run_entry()
                self.assertEqual(self.bm.read_bytes(), original)
                self.assertFalse(self.dirs.exists())

    def test_dangling_bookmark_and_legacy(self):
        self.bm.parent.mkdir()
        target = self.home / "indisponivel"
        self.bm.symlink_to(target)
        self.run_entry()
        self.assertTrue(self.bm.is_symlink())
        self.assertFalse(target.exists())
        self.bm.unlink()
        (self.home / ".gtk-bookmarks").touch()
        self.run_entry()
        self.assertFalse(self.dirs.exists())
        self.assertFalse(self.bm.exists())

    @unittest.skipUnless(shutil.which("xdg-user-dirs-update"), "xdg-user-dirs not installed")
    def test_new_home_real_xdg_and_glib(self):
        # Distro-provided defaults in a disposable config directory, stable in
        # C locale. Production obtains these and translations from the distro.
        (self.defaults / "user-dirs.defaults").write_text(
            "DOCUMENTS=Documentos\nDOWNLOAD=Downloads\nPICTURES=Imagens\n")
        self.run_entry()
        folders = [self.home / name for name in ("Documentos", "Downloads", "Imagens")]
        self.assertTrue(all(p.is_dir() for p in folders))
        self.assertEqual(self.bm.read_text().splitlines(), [p.as_uri() for p in folders])

    @unittest.skipUnless(shutil.which("xdg-user-dirs-update"), "xdg-user-dirs not installed")
    def test_xdg_disabled(self):
        (self.defaults / "user-dirs.conf").write_text("enabled=False\n")
        self.run_entry()
        self.assertFalse(self.dirs.exists())
        self.assertFalse(self.bm.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
