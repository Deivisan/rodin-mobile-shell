import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from validate import checked, package, sha, verify_signature

def entry(lic="LGPLv2", location="oss/aarch64/lipstick.rpm"):
    return ET.fromstring(f"""<package xmlns="http://linux.duke.edu/metadata/common"
      xmlns:rpm="http://linux.duke.edu/metadata/rpm"><name>lipstick-test</name>
      <arch>aarch64</arch><version epoch="0" ver="1" rel="1"/>
      <checksum type="sha256">abc</checksum><location href="{location}"/>
      <format><rpm:license>{lic}</rpm:license></format></package>""")

class Guards(unittest.TestCase):
    def test_good_and_corrupt_digest(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)/"meta"
            p.write_bytes(b"ok")
            self.assertEqual(checked(p, sha(b"ok")), b"ok")
            with self.assertRaises(ValueError):
                checked(p, sha(b"bad"))
    def test_open_candidate(self):
        self.assertEqual(package(entry(),"core")["disposition"],"review_foss_candidate")
    def test_proprietary(self):
        self.assertEqual(package(entry("Proprietary"),"core")["disposition"],"blocked_proprietary")
    def test_non_oss_path(self):
        self.assertEqual(package(entry(location="non-oss/aarch64/lipstick.rpm"),"core")["disposition"],
                         "blocked_proprietary")
    def test_unsigned_native(self):
        self.assertEqual(package(entry(),"native")["disposition"],"blocked_unsigned_native")
    def test_missing_license(self):
        with self.assertRaises(ValueError): package(entry(""),"core")
    def test_missing_key(self):
        import subprocess
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(subprocess.CalledProcessError):
                verify_signature(Path(t),{"key_fingerprint":"absent"})
if __name__ == "__main__":
    unittest.main()
