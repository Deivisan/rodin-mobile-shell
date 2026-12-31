"""Check the committed A/V clip with real FFmpeg; fail on muted or shifted audio."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import runpy
here=Path(__file__).resolve().parent
tool=runpy.run_path(str(here/"pulse.py"))
media=here/"rodin-av-pulse.mp4"
class Pulse(unittest.TestCase):
    def test_committed_streams(self):
        result=tool["inspect"](media)
        self.assertEqual(result["visual_onset_frames"],[30,60,90])
        self.assertTrue(all(abs(d)<=1000/30 for d in result["offset_ms"]))
        self.assertEqual(result["sha256"],"2626d1d4716911513dc87e92ec813d2b2a0024d352e5b0d16b15a40a701e03fb")
    def altered(self,filter):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        m=Path(temp.name)/"alternative.mp4"
        subprocess.run(["ffmpeg","-nostdin","-v","error","-i",media,"-map","0:v:0","-map","0:a:0",
                        "-c:v","copy","-af",filter,"-c:a","aac","-ac","1","-ar","48000","-t","4",m],timeout=15,check=True)
        return m
    def test_muted_rejected(self):
        with self.assertRaisesRegex(ValueError,"muted"):tool["inspect"](self.altered("volume=0"))
    def test_delayed_audio_rejected(self):
        with self.assertRaisesRegex(ValueError,"not aligned"):tool["inspect"](self.altered("adelay=250"))
    def test_keep_existing_file(self):
        cmd=[sys.executable,"-B",here/"pulse.py","build",media]
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
        self.assertNotEqual(r.returncode,0);self.assertIn("already exists",r.stderr)
if __name__=="__main__":unittest.main()
