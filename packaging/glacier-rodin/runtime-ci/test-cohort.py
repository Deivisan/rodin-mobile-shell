from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from cohort import LOCK, verify_packages, verify_repomd

HERE = Path(__file__).resolve().parent

class Cohort(unittest.TestCase):
    def test_exact_observed_metadata(self):
        self.assertEqual(verify_repomd(HERE/"observed-repomd.xml"),"OBS_INDEX_PIN_PASS")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"wrong.xml"
            p.write_bytes(b"modified")
            with self.assertRaises(ValueError):verify_repomd(p)
    def test_exact_packages_and_missing_or_wrong(self):
        pins=LOCK["install_exact_nemo_packages"]
        lines=[f"{n} {LOCK['packages'][n]['epoch']}:{LOCK['packages'][n]['version']} {LOCK['packages'][n]['arch']}" for n in pins]
        self.assertEqual(verify_packages("\n".join(lines)),"OBS_PACKAGE_PIN_PASS")
        with self.assertRaises(ValueError):verify_packages("\n".join(lines[1:]))
        with self.assertRaises(ValueError):verify_packages("\n".join([f"{pins[0]} 0:wrong aarch64",*lines[1:]]))
    def test_relocate_only_known_pc(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"lipstick.pc"
            p.write_text('prefix="/usr"\nlibdir=${prefix}/lib\nLibs: -llipstick-qt6\n')
            subprocess.run([sys.executable,str(HERE/"relocate-build-pc.py"),str(p),d],check=True)
            self.assertIn(f'prefix="{d}/usr"',p.read_text())
            self.assertIn('Libs: -L${libdir} -llipstick-qt6',p.read_text())
            self.assertNotEqual(subprocess.run([sys.executable,str(HERE/"relocate-build-pc.py"),str(p),d],capture_output=True).returncode,0)
if __name__=="__main__": unittest.main()
