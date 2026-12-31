#!/usr/bin/env python3
"""Offline against the real CLI & generated marker; no live Wayland, DRM or Qt."""
import importlib.machinery, importlib.util, json, os, pathlib, subprocess, sys, tempfile, unittest
from unittest import mock
HERE=pathlib.Path(__file__).resolve().parent
loader=importlib.machinery.SourceFileLoader("rodin_cage",str(HERE/"rodin-cage-probe"))
probe=importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name,loader));loader.exec_module(probe)
BIN=pathlib.Path(sys.argv.pop(1)).resolve()
CONTRACT=pathlib.Path(sys.argv.pop(1)).resolve() if len(sys.argv)>1 else None
class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.write("firmware/devicetree/base/compatible","xiaomi,rodin\0mediatek,mt6899\0")
        self.conn('card7-DSI-2');self.write('class/drm/card7/dev','226:7')
        self.conn('card3-Virtual-1')
    def write(self,p,v):
        f=self.root/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(v)
    def conn(self,n,state='connected',modes='1220x2712'):
        self.write('class/drm/'+n+'/status',state);self.write('class/drm/'+n+'/modes',modes)
    def denied(self):
        with self.assertRaises(probe.Blocked):probe.select(self.root)
    def test_panel_not_virtual_and_no_fixed_card_number(self):
        self.assertEqual(probe.select(self.root),dict(card='card7',connector='DSI-2',sysfs_dev='226:7',advertised_mode='1220x2712'))
    def test_donor_or_disconnected_or_wrong_native_mode(self):
        self.write("firmware/devicetree/base/compatible","mediatek,mt6899\0xiaomi,rodin\0");self.denied()
        self.write("firmware/devicetree/base/compatible","xiaomi,rodin\0")
        self.conn('card7-DSI-2','disconnected');self.denied()
        self.conn('card7-DSI-2',modes='1080x2400');self.denied()
    def test_native_generic_dt_requires_actual_canonical_identity(self):
        if not CONTRACT:self.skipTest("pass the pinned host contract to test its real identity evaluator")
        from importlib import import_module
        sys.path.insert(0,str(CONTRACT))
        try:
            fixture=import_module("test_export")
            root=self.root/'rootfs'
            for name,value in fixture.FILES.items():
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(value)
        finally:
            sys.path.pop(0)
        self.write("firmware/devicetree/base/compatible","mediatek,MT6899\0")
        self.assertEqual(probe.select(self.root,root=root,support=CONTRACT)['card'],'card7')
        (root/'etc/rodin-persist-marker').write_text("foreign")
        with self.assertRaises(probe.Blocked):probe.select(self.root,root=root,support=CONTRACT)
    def test_ambiguous_dsi_and_shared_card_are_blocked(self):
        self.conn('card2-DSI-1');self.denied()
        self.conn('card2-DSI-1','disconnected')
        for state in ('connected','unknown',''):
            self.conn('card7-HDMI-A-1',state);self.denied()
        self.conn('card7-HDMI-A-1','disconnected');self.assertEqual(probe.select(self.root)['card'],'card7')
    def test_symlink_or_wrong_rdev_never_opened(self):
        f=self.root/'card7';f.symlink_to('/dev/null')
        with self.assertRaises(probe.Blocked):probe.devnode(probe.select(self.root),self.root)
        f.unlink();f.touch()
        with self.assertRaises(probe.Blocked):probe.devnode(probe.select(self.root),self.root)
    def test_local_real_seat_only(self):
        p='Active=yes\nRemote=no\nType=tty\nClass=user\nSeat=seat0\n'
        self.assertEqual(probe.tags(p),'seat0')
        for v in ('Remote=no','Active=yes','Type=tty','Seat=seat0','Class=user'):
            with self.assertRaises(probe.Blocked):probe.tags(p.replace(v,''))
    def test_run_from_non_tty_never_starts_cage(self):
        with mock.patch.object(sys.stdin,'isatty',return_value=False),mock.patch.object(os,'execve') as ex:
            with self.assertRaises(probe.Blocked):probe.run(probe.select(self.root))
            ex.assert_not_called()
    def test_five_frames_and_visible_corner_identity(self):
        W,H=244,542;frames=[]
        for phase in range(5):
            ppm=subprocess.check_output([BIN,'--ppm',str(W),str(H),str(phase)])
            hdr,sz,maxval,data=ppm.split(b'\n',3);self.assertEqual((hdr,sz,maxval),(b'P6',b'244 542',b'255'))
            self.assertEqual(len(data),3*W*H);frames.append(data)
            def pix(x,y):return data[(y*W+x)*3:(y*W+x+1)*3].hex()
            self.assertEqual([pix(0,0),pix(W-1,0),pix(0,H-1),pix(W-1,H-1)],['f2e9dc','e35a76','69d4a0','f0ab40'])
            self.assertEqual(pix((100+175*phase)*W//1000,H//2),'44ed99' if phase%2 else 'ffc24a')
        self.assertEqual(len(set(frames)),5)
    def test_reject_invalid_sizes_and_untrusted_output_names_before_connect(self):
        for args in [('--ppm','2712','2712','0'),('--ppm','0','10','0'),('--ppm','20','30','5'),('--ppm','2x','2','0'),('--output','Virtual-1'),('--output','DSI-1"'),('--output','DSI-1/../1')]:
            self.assertEqual(subprocess.run([BIN,*args],capture_output=True).returncode,2)
if __name__=='__main__':unittest.main()
