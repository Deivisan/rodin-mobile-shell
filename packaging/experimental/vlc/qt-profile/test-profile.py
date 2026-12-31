import hashlib
import os
from types import SimpleNamespace
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
launch=runpy.run_path(str(HERE/"vlc-rodin"))
stage_api=runpy.run_path(str(HERE/"stage-profile.py"))
stage=stage_api["stage"]

class Profile(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.d=Path(tmp.name)
        sock_path=self.d/"wayland-0"
        # These unit tests exercise argv/path/state, not a running compositor.
        mocked=patch.object(Path,"is_socket",lambda path:path==sock_path)
        self.addCleanup(mocked.stop); mocked.start()
        real_lstat=Path.lstat
        meta=patch.object(Path,"lstat",lambda path,*a,**k: SimpleNamespace(st_uid=os.geteuid(),st_mode=0o140700) if path==sock_path else real_lstat(path,*a,**k))
        self.addCleanup(meta.stop);meta.start()
        self.env={"XDG_RUNTIME_DIR":str(self.d),"DISPLAY":":0","VLC_PLUGIN_PATH":"wrong"}
    def test_empty_qt_uses_default_socket(self):
        a,e=launch["prepare"]([], self.env)
        self.assertEqual(a[:3],["/usr/bin/vlc","--intf","qt"])
        self.assertNotIn("DISPLAY",e);self.assertEqual(e["QT_QPA_PLATFORM"],"wayland")
        self.assertEqual(e["VLC_PLUGIN_PATH"],str(launch["LIB"]))
        self.assertEqual(e["WAYLAND_DISPLAY"],str(self.d/"wayland-0"))
        self.assertIn("--wl-display="+str(self.d/"wayland-0"),a)
        self.assertIn("--no-embedded-video",a); self.assertIn("rodin_wl_shm",a)
        self.assertIn("--avcodec-hw=none",a); self.assertNotIn("--no-audio",a)
        self.assertEqual(self.env["DISPLAY"],":0")
    def test_absolute_socket(self):
        launch["prepare"]([], {"WAYLAND_DISPLAY":str(self.d/"wayland-0")})
    def test_inherited_fd_never_uses_different_socket(self):
        for fd in ("0","42",""):
            with self.assertRaisesRegex(ValueError,"WAYLAND_SOCKET"):
                launch["prepare"]([],dict(self.env,WAYLAND_SOCKET=fd))
    def test_relative_escape_and_symlink(self):
        for name in ("../wayland-0","a/../../wayland-0"):
            with self.assertRaises(ValueError):
                launch["prepare"]([],dict(self.env,WAYLAND_DISPLAY=name))
        with patch.object(Path,"is_symlink",return_value=True):
            with self.assertRaises(ValueError):launch["prepare"]([],self.env)
    def test_foreign_socket_owner(self):
        with patch.object(Path,"lstat",return_value=SimpleNamespace(st_mode=0o140700,st_uid=os.geteuid()+1)):
            with self.assertRaisesRegex(ValueError,"socket ou diretório"):
                launch["prepare"]([],self.env)
    def test_missing_socket(self):
        with self.assertRaises(ValueError):
            launch["prepare"]([],dict(self.env, WAYLAND_DISPLAY="absent"))
    def test_no_cwd_socket_default(self):
        with self.assertRaises(ValueError): launch["prepare"]([],{})
    def test_spaced_and_option_like_files(self):
        files=[self.d/"video #1 %.mp4",self.d/":option",self.d/"--help"]
        for f in files: f.touch()
        a,_=launch["prepare"](files,self.env)
        self.assertEqual(a[-3:],[f.as_uri() for f in files])
        self.assertIn("%23",a[-3]); self.assertIn("%25",a[-3])
    def test_nonfile_and_remote_uri(self):
        for path in ("https://example.invalid/f.mp4",str(self.d/"absent"), "--help"):
            with self.subTest(path=path),self.assertRaises(ValueError):
                launch["prepare"]([path],self.env)
    def test_incorrect_plugin_bytes(self):
        p=self.d/"not-plugin";p.write_bytes(b"wrong")
        with self.assertRaises(ValueError):launch["verify_file"](p,"0"*64)
    def test_staging_is_opt_in_and_refuses_bad_inputs(self):
        sdk=self.d/"sdk"; (sdk/"lib").mkdir(parents=True); src=sdk/"lib/libvlccore.so.9.0.1"
        src.write_bytes(b"mock core"); out=self.d/"new"
        with self.assertRaises(ValueError):stage(sdk,[],out)
        self.assertFalse(out.exists())
    def test_staging_layout_and_no_overwrite(self):
        # These bytes are test doubles only, never load or ship them.
        mod=stage.__globals__["mod"]
        sdk=self.d/"sdk"; (sdk/"lib").mkdir(parents=True)
        core=sdk/"lib/libvlccore.so.9.0.1"; core.write_bytes(b"fixture core")
        fs=[]; pins={}
        for i,name in enumerate(mod["PLUGINS"]):
            f=self.d/name; f.write_bytes(f"fixture {i}".encode()); fs.append(f)
            pins[name]=hashlib.sha256(f.read_bytes()).hexdigest()
        out=self.d/"new"
        with patch.dict(mod, {"CORE_SHA":hashlib.sha256(core.read_bytes()).hexdigest(),"PLUGINS":pins}), \
                patch.dict(mod["verify_plugins"].__globals__, {"PLUGINS":pins}):
            stage(sdk,fs,out)
            self.assertTrue((out/"usr/lib/rodin-vlc-qt/vlc-rodin").stat().st_mode & 0o100)
            self.assertTrue((out/"usr/share/rodin-mobile/applications/vlc.desktop").is_file())
            self.assertFalse((out/"usr/share/applications/vlc.desktop").exists())
            with self.assertRaises(ValueError):stage(sdk,fs,out)
    def test_desktop_entry(self):
        entry=(HERE/"vlc.desktop").read_text().splitlines()
        self.assertIn("Exec=/usr/lib/rodin-vlc-qt/vlc-rodin %F",entry)
        subprocess.run(["desktop-file-validate", HERE/"vlc.desktop"],check=True)

if __name__=="__main__":unittest.main()
