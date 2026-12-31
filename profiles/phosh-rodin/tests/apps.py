#!/usr/bin/python3
"""Run the real setup entry point with disposable XDG desktop files and GSettings."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ENTRY = os.environ.get("PHOSH_APP_TEST_ENTRY", str(Path(__file__).resolve().parents[1] / "bin/setup.py"))
SCHEMA = """<schemalist><schema id="mobi.phosh.shell" path="/mobi/phosh/shell/">
<key name="favorites" type="as"><default>[]</default></key>
<key name="force-adaptive" type="as"><default>[]</default></key></schema></schemalist>"""


class Apps(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        home = Path(td.name)
        self.apps = home / "data/applications"
        self.apps.mkdir(parents=True)
        schema = home / "schema"
        schema.mkdir()
        (schema / "apps.gschema.xml").write_text(SCHEMA)
        subprocess.run(["glib-compile-schemas", "--strict", str(schema)], check=True)
        self.env = dict(os.environ, HOME=str(home), GSETTINGS_SCHEMA_DIR=str(schema),
                        GSETTINGS_BACKEND="keyfile", XDG_CONFIG_HOME=str(home / "cfg"),
                        XDG_DATA_HOME=str(home / "data"), XDG_DATA_DIRS=str(home / "none"),
                        XDG_CURRENT_DESKTOP="Phosh:GNOME",
                        DCONF_PROFILE="/usr/share/phosh-rodin/dconf-profile")

    def app(self, desktop, extra=""):
        (self.apps / desktop).write_text(
            "[Desktop Entry]\nType=Application\nName=Fixture\nExec=/bin/true\n" + extra)

    def seed(self):
        subprocess.run([ENTRY], env=self.env, check=True, timeout=5)

    def values(self, key):
        return subprocess.check_output(["gsettings", "get", "mobi.phosh.shell", key],
                                       env=self.env, text=True).strip()

    def test_only_visible_installed_no_duplicate_aliases(self):
        for app in ("org.mozilla.firefox.desktop", "google-chrome.desktop", "com.google.Chrome.desktop",
                    "org.ladybird.Ladybird.desktop", "ai.opencode.desktop.dev.desktop",
                    "opencode-dev.desktop", "org.telegram.desktop.desktop", "vlc.desktop",
                    "other.desktop"):
            self.app(app)
        self.app("firefox.desktop", "NoDisplay=true\n")
        self.app("chromium.desktop", "OnlyShowIn=KDE;\n")
        self.seed()
        expected = ["org.mozilla.firefox.desktop", "google-chrome.desktop",
                    "org.ladybird.Ladybird.desktop", "org.telegram.desktop.desktop",
                    "ai.opencode.desktop.dev.desktop", "vlc.desktop"]
        for key in ("favorites", "force-adaptive"):
            self.assertEqual(self.values(key), str(expected))

    def test_provision_later_after_first_empty_login(self):
        self.seed()
        self.assertEqual(self.values("favorites"), "@as []")
        self.app("org.ladybird.Ladybird.desktop")
        self.seed()
        self.assertEqual(self.values("favorites"), "['org.ladybird.Ladybird.desktop']")

    def test_empty_user_choice_not_treated_as_unset(self):
        self.app("vlc.desktop")
        subprocess.run(["gsettings", "set", "mobi.phosh.shell", "favorites", "[]"],
                       env=self.env, check=True)
        self.seed()
        self.assertEqual(self.values("favorites"), "@as []")
        self.assertEqual(self.values("force-adaptive"), "['vlc.desktop']")


if __name__ == "__main__":
    unittest.main(verbosity=2)
