from pathlib import Path
import base64,hashlib,unittest
from PIL import Image
from verify_frame import verify
class Render(unittest.TestCase):
    def setUp(self):
        with Image.open(Path(__file__).with_name('native-lipstick-test-frame.png')) as png:
            self.raw=b'P6\n240 400\n255\n'+png.tobytes()
    def receipt(self,raw):
        return 'kernel=6.6.166-test machine=aarch64\nwl_compositor_roundtrip=1\nGL_READBACK_MATCH:\nFRAME_SHA256='+hashlib.sha256(raw).hexdigest()+'\nFRAME_PPM_B64='+base64.b64encode(raw).decode()+'\n'
    def test_real_png_roundtrip(self):
        im,(h,b,w)=verify(self.receipt(self.raw))
        self.assertEqual((h,b,w),('40a85e00fc728ae3937554577b111a267b8712e482bb1ace0ee14df0f84c5909',54000,17602))
    def test_blank(self):
        with self.assertRaises(ValueError):verify(self.receipt(self.raw[:15]+bytes(288000)))
    def test_fake_target(self):
        with self.assertRaises(ValueError):verify(self.receipt(self.raw).replace('aarch64','x86_64'))
    def test_stale_output(self):
        with self.assertRaises(ValueError):verify(self.receipt(self.raw).replace('wl_compositor_roundtrip=1','wl_compositor_roundtrip=0'))
    def test_wrong_digest(self):
        with self.assertRaises(ValueError):verify(self.receipt(self.raw).replace('40a8','bad0',1))
