"""Synthetic lines test the classification; no asserted real draw or playback."""
import pathlib,runpy,unittest
p=pathlib.Path(__file__).with_name("inspect-run.py")
d=runpy.run_path(str(p)); classify=d["classify"]; pin=d["PULSE_SHA"]
BASE='\n'.join('main debug: using '+k+' module "'+v+'"' for k,v in d["EXPECTED"].items())
class Test(unittest.TestCase):
    def test_expected_lines_alone_never_claim_optics(self):
        x=classify(BASE+'\nmain debug: using interface module "hotkeys"',pin)
        self.assertEqual(x["backend_lines"],"expected_backend_lines")
        self.assertTrue(x["known_h264_aac_sample"])
        for k in ("physical_scanout","audio","controls","hardware_decode"):self.assertIsNone(x[k])
    def test_dummy_not_qt(self):
        self.assertIn("interface",classify(BASE.replace('"qt"','"dummy"'),pin)["missing"])
    def test_wrong_or_second_output(self):
        for extra in ('main debug: using vout display module "gl"','main debug: using vout window module "qt"','main debug: using video decoder module "avcodec_vaapi"'):
            self.assertEqual(classify(BASE+'\n'+extra,pin)["backend_lines"],"wrong_or_multiple_backend")
    def test_wrong_clip_and_incomplete_log(self):
        self.assertFalse(classify(BASE,"0"*64)["known_h264_aac_sample"])
        self.assertEqual(classify("VLC initialized",pin)["backend_lines"],"missing_backend")
if __name__=="__main__":unittest.main()
