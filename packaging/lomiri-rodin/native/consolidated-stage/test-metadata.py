#!/usr/bin/env python3
from pathlib import Path
import os
import subprocess
import tempfile
import unittest

PINS={"deviceinfo":"0.2.0","properties-cpp":"0.0.3","process-cpp":"3.0.0",
      "gsettings-qt":"1.1.1","liblomiri-api":"0.2.0","lomiri-shell-application":"28","Qt5Sensors":"5.15.19"}
SCRIPT=Path(__file__).with_name("metadata.sh")


class Metadata(unittest.TestCase):
    def test_all_pins_and_any_absent_or_wrong_version_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            def install(name, version):
                (base/f"{name}.pc").write_text(f"Name: {name}\nDescription: fixture\nVersion: {version}\n")
            for name,version in PINS.items():install(name, version)
            env={**os.environ,"PKG_CONFIG_PATH":"","PKG_CONFIG_LIBDIR":tmp,"PKG_CONFIG_SYSROOT_DIR":""}
            def run():
                return subprocess.run(["bash",str(SCRIPT)],env=env,text=True,capture_output=True)
            r=run()
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(dict(line.split("=") for line in r.stdout.splitlines()),PINS)
            for module,version in PINS.items():
                with self.subTest(module=module):
                    file=base/f"{module}.pc"
                    file.unlink()
                    self.assertNotEqual(run().returncode,0)
                    install(module,"999.0")
                    self.assertNotEqual(run().returncode,0)
                    install(module,version)


if __name__ == "__main__":
    unittest.main()
