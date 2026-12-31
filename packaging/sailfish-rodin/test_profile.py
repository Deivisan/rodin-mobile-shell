# SPDX-License-Identifier: MIT
import hashlib, json, os, shutil, subprocess as sp, tempfile, unittest
from pathlib import Path
from profile import render
BASE=Path(__file__).resolve().parent
class Profile(unittest.TestCase):
    def test_geometry(self):
        self.assertIn('cutouts=[[571,0,78,102]]', render('xiaomi,rodin',(1220,2712),1.5))
    def test_fixture_exact(self):
        self.assertEqual((BASE/'99-sailfish-rodin.ini').read_text(), render('xiaomi,rodin',(1220,2712),1.5))
    def test_wrong_panel(self):
        for size in ((0,0),(390,867),(2712,1220),(1080,2400)):
            with self.subTest(size=size), self.assertRaises(ValueError):render('xiaomi,rodin',size,1.5)
    def test_wrong_device(self):
        with self.assertRaises(ValueError):render('xiaomi,moonstone',(1220,2712),1.5)
    def test_wrong_ratio(self):
        for val in (0,-1,'NaN','infinity',4.2):
            with self.subTest(val=val),self.assertRaises(ValueError): render('xiaomi,rodin',(1220,2712),val)
    def test_asset_quantization(self):
        for ratio,asset in [(1,'1.0'),(1.525,'1.5'),(1.625,'1.75'),(2,'2.0'),(2.25,'2.5'),(3.125,'2.5')]:
            with self.subTest(ratio=ratio):
                self.assertIn(f"theme_icon_subdir='z{asset}'",render('xiaomi,rodin',(1220,2712),ratio))
    def test_real_dconf(self):
        with tempfile.TemporaryDirectory() as d:
            tmp=Path(d); src=tmp/'keys';src.mkdir()
            shutil.copyfile(BASE/'99-sailfish-rodin.ini',src/'99-sailfish-rodin.ini')
            sp.run(['dconf','compile',tmp/'vendor',src],check=True)
            prof=tmp/'profile';prof.write_text('file-db:'+str(tmp/'vendor')+'\n')
            env={**os.environ,'DCONF_PROFILE':str(prof)}
            keys={'theme_pixel_ratio':'1.5','theme_icon_subdir':"'z1.5'",'cutouts':'[[571, 0, 78, 102]]'}
            for k,want in keys.items():
                self.assertEqual(sp.check_output(['dconf','read','/desktop/sailfish/silica/'+k],env=env,text=True).strip(), want)
    def test_pinned_panel(self):
        self.assertEqual(hashlib.sha256((BASE/'panel-profile.json').read_bytes()).hexdigest(),'a29bc033583d0f7371403bc0397b879517e9394718bbf52bd1a281c6e85a7678')
    def test_solver_baseline(self):
        r=json.loads((BASE/'evidence/ui-core-5.2.0.22.json').read_text()); pkgs=r['packages']
        self.assertEqual(r['summary']['packages'],len(pkgs))
        self.assertEqual(len({p['name'] for p in pkgs}),len(pkgs))
        self.assertEqual(r['summary']['distribution'],{'oss':390,'non-oss':54})
        self.assertLessEqual({p['arch'] for p in pkgs},{'aarch64','noarch'})
        self.assertFalse({'aliendalvik','waydroid'} & {p['name'] for p in pkgs})
        self.assertEqual(sum(p['rpm_bytes'] for p in pkgs),172061173)
        for n in ('lipstick-jolla-home-qt5','sailfishsilica-qt5','jolla-settings','patterns-sailfish-ui'):
            self.assertEqual(next(p['distribution'] for p in pkgs if p['name']==n),'non-oss')
        for p in pkgs:self.assertRegex(p['sha256'],r'^[a-f0-9]{64}$')
if __name__=='__main__':unittest.main()
