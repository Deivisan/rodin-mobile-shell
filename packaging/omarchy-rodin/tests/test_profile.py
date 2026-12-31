import configparser,importlib.util,json,os,pathlib,runpy,subprocess,sys,tempfile,unittest
from pathlib import Path
P=Path(__file__).resolve().parents[1]
seed=runpy.run_path(str(P/'seed-home.py'))
catalog=json.loads((P/'daily.json').read_text())
class DailyProfile(unittest.TestCase):
 def setUp(self): self.tmp=tempfile.TemporaryDirectory();self.d=Path(self.tmp.name)
 def tearDown(self): self.tmp.cleanup()
 def app(self,name,extra='',folder=None):
  p=(folder or self.d) / name;p.write_text('[Desktop Entry]\nType=Application\nName=Demo\nExec=demo\n'+extra)
 def test_installed_only(self):self.assertEqual(seed['entries']([self.d],catalog),[])
 def test_exact_ids(self):
  names=['firefox.desktop','google-chrome.desktop','org.ladybird.Ladybird.desktop','ai.opencode.desktop.dev.desktop','org.telegram.desktop.desktop','vlc.desktop']
  for n in names:self.app(n)
  self.assertEqual(seed['entries']([self.d],catalog),[n[:-8] for n in names])
 def test_not_substring(self):
  for n in ['evil-firefox.desktop','vlc-copy.desktop','org.kde.kalk.desktop']:self.app(n)
  self.assertEqual(seed['entries']([self.d],catalog),[])
 def test_hidden_local_override_and_alias(self):
  local=self.d/'user';local.mkdir();self.app('firefox.desktop');self.app('firefox.desktop','Hidden=true\n',local);self.app('firefox-esr.desktop')
  self.assertEqual(seed['entries']([local,self.d],catalog),['firefox-esr'])
 def test_no_display_and_duplicates(self):
  self.app('org.videolan.VLC.desktop');self.app('vlc.desktop');self.app('firefox.desktop','NoDisplay=true\n')
  self.assertEqual(seed['entries']([self.d],catalog),['vlc'])
 def test_user_layout_preserved(self):
  cfg=self.d/'omarchy-mobile';cfg.mkdir();(cfg/'home.json').write_bytes(b'original')
  subprocess.run([sys.executable,P/'seed-home.py'],env={**os.environ,'XDG_CONFIG_HOME':str(self.d)},check=True)
  self.assertEqual((cfg/'home.json').read_bytes(),b'original')
 def test_existing_output_rejected(self):
  result=subprocess.run([sys.executable,P/'prepare.py',self.d,self.d],capture_output=True);self.assertNotEqual(result.returncode,0);self.assertFalse(list(self.d.iterdir()))
 def test_wrong_upstream_fails_before_writing(self):
  out=self.d/'out'; r=subprocess.run([sys.executable,P/'prepare.py',self.d,out],capture_output=True);self.assertNotEqual(r.returncode,0);self.assertFalse(out.exists())
if __name__=='__main__':unittest.main()
