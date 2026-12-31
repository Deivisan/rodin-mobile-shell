#!/usr/bin/env python3
"""Execute the actual locale helper in a disposable process; no locale-gen."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

P=Path(__file__).resolve().parents[1]
ENTRY=Path(os.environ.get("PHOSH_LOCALE_TEST_ENTRY",str(P/"bin/session-locale")))


class Tests(unittest.TestCase):
    def test_inherited_c_does_not_override_generated_portuguese_locale(self):
        listed = subprocess.check_output(["locale","-a"],text=True).lower().splitlines()
        if not any(x in listed for x in ("pt_br.utf8","pt_br.utf-8")):
            self.skipTest("host locale pt_BR unavailable; no global changes")
        env=dict(os.environ, LC_ALL="C", LANG="C", LC_TIME="C", LC_CTYPE="C",
                 LC_MESSAGES="C", LANGUAGE="en", LC_NUMERIC="C")
        source='. "$1"; printf "%s|%s|%s\\n" "$LANG" "$LANGUAGE" "$LC_NUMERIC"; date -d 2026-12-30 "+%A %B"; locale charmap'
        out=subprocess.check_output(["/bin/sh","-ec",source,"locale-test",ENTRY],text=True,env=env)
        lines=out.splitlines()
        self.assertEqual(lines[0],"pt_BR.UTF-8|pt_BR:pt|C")
        self.assertTrue(lines[1].startswith("quarta") and lines[1].endswith("dezembro"))
        self.assertEqual(lines[2],"UTF-8")
        self.assertEqual(env["LC_ALL"],"C")

    def test_missing_locale_leaves_foreign_environment_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"locale"
            path.write_text("#!/bin/sh\nprintf 'C\\nC.utf8\\n'\n");path.chmod(0o755)
            env=dict(os.environ, PATH=tmp+":"+os.environ["PATH"], LANG="C",
                     LC_ALL="C", LANGUAGE="en",LC_TIME="C")
            p=subprocess.run(["/bin/sh","-ec",'. "$1"; printf "%s|%s|%s" "$LANG" "$LC_ALL" "$LANGUAGE"',"locale-test",ENTRY],text=True,capture_output=True,env=env,check=True)
            self.assertEqual(p.stdout,"C|C|en")
            self.assertIn("não gerado",p.stderr)

if __name__=="__main__":unittest.main()
