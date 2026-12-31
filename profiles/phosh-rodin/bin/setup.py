#!/usr/bin/python3
"""Seed installed mobile favorites. No install, removal, or desktop-wide changes."""
import os
import sys

# One launcher per app, not one per category. Keep distinct installed browsers.
# Rodin's live desktop IDs first; aliases cover other package generations.
GROUPS = (
    ("firefox.desktop", "org.mozilla.firefox.desktop"),
    ("google-chrome.desktop", "com.google.Chrome.desktop"),
    ("org.ladybird.Ladybird.desktop",),
    ("chromium.desktop",),
    ("org.telegram.desktop.desktop", "telegramdesktop.desktop"),
    ("ai.opencode.desktop.dev.desktop", "opencode-dev.desktop", "ai.opencode.desktop", "opencode.desktop"),
    ("vlc.desktop", "org.videolan.VLC.desktop"),
)


def available(groups, visible):
    found = []
    for group in groups:
        for candidate in group:
            if visible(candidate):
                found.append(candidate)
                break
    return found


def main():
    if os.environ.get("DCONF_PROFILE") != "/usr/share/phosh-rodin/dconf-profile":
        return 2
    from gi.repository import Gio

    conf = Gio.Settings.new("mobi.phosh.shell")

    # PyGObject can raise TypeError instead of returning None when a launcher
    # is absent. Enumerate installed entries once; never construct absent IDs.
    installed = {app.get_id() for app in Gio.AppInfo.get_all() if app.should_show()}
    chosen = available(GROUPS, installed.__contains__)
    if not chosen:
        # The compiled defaults are already empty. Do not turn a not-yet
        # provisioned home into a persistent, explicitly empty preference.
        return 0
    for key in ("favorites", "force-adaptive"):
        if conf.get_user_value(key) is None:
            conf.set_strv(key, chosen)
    Gio.Settings.sync()
    return 0


if __name__ == "__main__":
    sys.exit(main())
