#!/usr/bin/python3
"""Seed favorites present in this installation, never install/remove GUI apps."""
import os
from pathlib import Path
import sys

# Include desktop IDs actually used in different package generations.
GROUPS = (("firefox.desktop","org.mozilla.firefox.desktop","chromium.desktop","com.google.Chrome.desktop"),
          ("org.telegram.desktop.desktop","telegramdesktop.desktop"),
          ("opencode-dev.desktop","ai.opencode.desktop","opencode.desktop"),
          ("vlc.desktop","org.videolan.VLC.desktop"))
def available(ids, exists):
    return [candidate for group in ids for candidate in group if exists(candidate)]
def main():
    if os.environ.get("DCONF_PROFILE") != "/usr/share/phosh-rodin/dconf-profile":
        return 2
    from gi.repository import Gio, GLib
    conf=Gio.Settings.new("mobi.phosh.shell")
    def visible(app_id):
        app=Gio.DesktopAppInfo.new(app_id)
        return app is not None and app.should_show()
    chosen=available(GROUPS,visible)
    for key in ("favorites","force-adaptive"):
        # Respect explicit user choices (including an empty list). An empty
        # runtime doesn't justify placeholders from another installation.
        if conf.get_user_value(key) is None:
            conf.set_strv(key,chosen)
    Gio.Settings.sync()
    return 0
if __name__=="__main__":
    sys.exit(main())
