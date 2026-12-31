import importlib.util,pathlib,unittest
f=pathlib.Path(__file__).resolve().parents[1]/"doctor.py"
s=importlib.util.spec_from_file_location("doctor",f);doctor=importlib.util.module_from_spec(s);s.loader.exec_module(doctor)
class NoSyntheticSuccess(unittest.TestCase):
 def test_no_bus(self):
    p=doctor.summarize((set(),set()),{})
    self.assertEqual(p['wifi'],'not-running-or-not-visible')
    self.assertEqual(p['screen_lock_gdm'],'not-running-or-not-visible')
    self.assertEqual(p['real_authentication'],'not-tested')
 def test_present_is_not_working(self):
    p=doctor.summarize(({'org.gnome.DisplayManager','org.freedesktop.NetworkManager'},{'org.freedesktop.portal.Desktop'}),{'pipewire':True})
    self.assertEqual(p['screen_lock_gdm'],'service-present')
    self.assertEqual(p['wifi'],'service-present')
    self.assertEqual(p['camera_capture'],'not-tested')
    self.assertEqual(p['microphone_capture'],'not-tested')
    self.assertEqual(p['real_authentication'],'not-tested')
    self.assertEqual(p['audio'],'socket-visible')
