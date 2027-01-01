#!/usr/bin/env python3
"""Private desktop discovery/precedence regression; never launches an app."""
import argparse
import configparser
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
GATE = runpy.run_path(str(ROOT / "tools/plasma-vlc-xdg.py"))
SEED = ROOT / "tools/kde-rodin-seed.py"


def rejected(root):
    try:
        GATE["xdg_dirs"](root)
    except (OSError, ValueError):
        return
    raise AssertionError("unvetted overlay admitted")


def gate_cases(exact=None):
    with tempfile.TemporaryDirectory() as tmp:
        usr = Path(tmp) / "usr"
        usr.mkdir()
        assert GATE["xdg_dirs"](usr) == GATE["STOCK"]
        app = usr / "share/rodin-mobile/applications/vlc.desktop"
        app.parent.mkdir(parents=True)
        app.write_text("unexpected")
        rejected(usr)
        app.unlink()
        assert GATE["xdg_dirs"](usr) == GATE["STOCK"]
        if exact is None:
            print("PASS absent/partial admission; exact retained artifact QA NOT_RUN")
            return
        # Real prior outputs, not a fabricated positive fixture.
        shutil.rmtree(usr)
        shutil.copytree(exact, usr)
        assert GATE["xdg_dirs"](usr) == GATE["VLC_XDG"]
        for rel in ("share/rodin-mobile/applications/vlc.desktop",
                    "lib/rodin-vlc-qt/vlc-rodin",
                    "lib/rodin-vlc-qt/plugins/librodin_xdg_stable_plugin.so",
                    "lib/rodin-vlc-qt/plugins/librodin_wl_shm_plugin.so",
                    "lib/libvlccore.so.9.0.1"):
            file = usr / rel
            original = file.read_bytes()
            file.write_bytes(original + b"x")
            rejected(usr)
            file.write_bytes(original)
            assert GATE["xdg_dirs"](usr) == GATE["VLC_XDG"]
        wrapper = usr / "lib/rodin-vlc-qt/vlc-rodin"
        wrapper.chmod(0o644)
        rejected(usr)
        wrapper.chmod(0o755)
        unknown = app.parent / "unknown.desktop"
        unknown.touch()
        rejected(usr)
        unknown.unlink()
        services = app.parent.parent / "dbus-1"
        services.mkdir()
        rejected(usr)
        services.rmdir()
        renamed = app.with_name("held.desktop")
        app.rename(renamed)
        app.symlink_to(renamed)
        rejected(usr)
        app.unlink()
        renamed.rename(app)
        assert GATE["xdg_dirs"](usr) == GATE["VLC_XDG"]
        app.unlink()
        assert GATE["xdg_dirs"](usr) == GATE["STOCK"]
        print("PASS retained overlay + real core hashes, 9 tamper/extra/link/mode negatives, removal rollback")


def desktop(path, exe, mime, extra=""):
    path.write_text("[Desktop Entry]\nType=Application\nName=VLC\n"
                    f"Exec={exe} %F\nTryExec={exe}\nCategories=AudioVideo;Video;\n"
                    f"MimeType={mime};\n" + extra)


def resolver_case(stock, overlay, hide=False, invalid=False, bad_order=False):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        home, share, data, profile = (base / p for p in ("home", "share", "layer", "profile"))
        for p in (home, share / "applications", data / "applications", profile):
            p.mkdir(parents=True)
        (profile / "kde-rodin.enabled").touch()
        (profile / "kde-rodin-folio-home.enabled").touch()
        a = share / "applications/vlc.desktop"
        b = data / "applications/vlc.desktop"
        # The fixture executables are never executed. Distinct valid paths and
        # MIME claims make the chosen desktop-file ID observable.
        if stock:
            desktop(a, "/usr/bin/true", "video/mp4")
        if overlay:
            desktop(b, "/usr/bin/false", "video/webm", "Hidden=true\n" if hide else
                    "TryExec=/usr/bin/definitely-missing\n" if invalid else "")
        (share / "applications/vim.desktop").write_text(
            "[Desktop Entry]\nType=Application\nName=Vim\nExec=/usr/bin/true\nCategories=Utility;\n")
        dirs = "/foreign:/usr/share" if bad_order else (
            "/usr/share/rodin-mobile:/usr/share" if overlay else "/usr/share")
        prefix = ["bwrap", "--die-with-parent", "--tmpfs", "/", "--ro-bind", "/usr", "/usr",
                  "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
                  "--symlink", "usr/bin", "/bin", "--tmpfs", "/usr/share",
                  "--dir", "/home", "--bind", str(home), "/home/lab",
                  "--dir", "/lab-runtime", "--ro-bind", str(profile), "/lab-profile-config",
                  "--ro-bind", str(share / "applications"), "/usr/share/applications",
                  "--ro-bind", str(data), "/usr/share/rodin-mobile",
                  "--ro-bind", str(SEED), "/seed.py", "--clearenv",
                  "--setenv", "PATH", "/usr/bin:/bin", "--setenv", "HOME", "/home/lab",
                  "--setenv", "XDG_RUNTIME_DIR", "/lab-runtime", "--setenv", "XDG_DATA_DIRS", dirs,
                  "--", "/usr/bin/python3", "/seed.py", "--ephemeral-home", "/home/lab",
                  "--applications", "/usr/share/applications"]
        process = subprocess.run(prefix, capture_output=True, text=True)
        if bad_order:
            assert process.returncode != 0 and "unexpected private XDG data order" in process.stderr
            assert not (home / ".config").exists()
            return
        assert process.returncode == 0, process.stderr
        result = json.loads(process.stdout)
        accepted = not (hide or invalid)
        assert result["visible"]["vlc"] == (["vlc.desktop"] if accepted else [])
        assert result["masked"] == 1
        pref = configparser.ConfigParser()
        pref.read(home / ".config/mimeapps.list")
        chosen_mime = "video/webm" if overlay else "video/mp4"
        assert dict(pref["Default Applications"]) == ({} if not accepted else
            {chosen_mime: "vlc.desktop;"})
        folio = configparser.ConfigParser()
        folio.read(home / ".config/rodin-folio-home.ini")
        pinned = json.loads(folio["RodinHome"]["dock"])
        assert pinned == (["vlc.desktop"] if accepted else [])
        assert not (home / ".local/share/applications/vlc.desktop").exists()
        # GIO consumes the same XDG ordering, not a custom simulated resolver.
        if accepted:
            env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home / ".config"),
                       XDG_CONFIG_DIRS=str(base / "etc"),
                       XDG_DATA_HOME=str(home / ".local/share"),
                       XDG_DATA_DIRS=(str(data) + ":" if overlay else "") + str(share),
                       XDG_CURRENT_DESKTOP="KDE", XDG_CACHE_HOME=str(base / "cache"))
            env.pop("DBUS_SESSION_BUS_ADDRESS", None)
            out = subprocess.check_output(["/usr/bin/python3", "-c",
                "from gi.repository import Gio; a=Gio.DesktopAppInfo.new('vlc.desktop');"
                "print(a.get_filename(),a.get_executable(),sep='\\n')"], env=env, text=True).splitlines()
            assert out == [str(b if overlay else a), "/usr/bin/false" if overlay else "/usr/bin/true"], out
        # Seeding must not override pre-existing user MIME or the source entries.
        old = b"# private choices\n[Default Applications]\ntext/plain=vim.desktop;\n"
        pref_file = home / ".config/mimeapps.list"
        pref_file.write_bytes(old)
        before = {p: p.read_bytes() for p in (a, b) if p.exists()}
        subprocess.run(prefix, check=True, capture_output=True)
        assert pref_file.read_bytes() == old
        assert all(p.read_bytes() == value for p, value in before.items())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--exact-usr", type=Path, help="optional real retained profile + exact libvlccore")
    a = p.parse_args()
    gate_cases(a.exact_usr)
    # Same ID, overlay-only, stock-only, invisible/invalid shadow, bad XDG.
    for opts in (dict(stock=True, overlay=True), dict(stock=False, overlay=True),
                 dict(stock=True, overlay=False), dict(stock=True, overlay=True, hide=True),
                 dict(stock=True, overlay=True, invalid=True),
                 dict(stock=True, overlay=True, bad_order=True)):
        resolver_case(**opts)
    print("PASS 6 private seed/GIO discovery cases; source/MIME preservation; no application launched")


if __name__ == "__main__":
    main()
