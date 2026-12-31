# SPDX-License-Identifier: MIT
import importlib.util
import json
from pathlib import Path
import re
import unittest
import tempfile

HERE=Path(__file__).resolve().parent
def module(name, path):
    spec=importlib.util.spec_from_file_location(name,HERE/path)
    m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
toolkit=module("toolkit","check-toolkit.py")
stage=module("stage","stage-inputs.py")

class Receipt(unittest.TestCase):
    def test_toolkit(self):
        versions={n:r["version"] for n,r in toolkit.LOCK["toolkit"].items()}
        def receipt(rows):return "\n".join(f"{n} {v}" for n,v in rows.items())
        self.assertEqual(toolkit.errors(receipt(versions)),[])
        versions["zeitgeist"]="wrong"
        self.assertTrue(any(x.startswith("zeitgeist:") for x in toolkit.errors(receipt(versions))))
        versions.pop("lttng-ust")
        self.assertTrue(any(x.startswith("lttng-ust:") for x in toolkit.errors(receipt(versions))))
        names=re.search(r"toolkit=\((.*?)\)",(HERE/"build-ci.sh").read_text(),re.S).group(1).split()
        self.assertEqual(set(names),set(toolkit.LOCK["toolkit"]))
    def test_wrong_archive(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"archive"; p.write_bytes(b"wrong")
            with self.assertRaises(ValueError): stage.stage("api28",p,Path(d)/"target")
            self.assertFalse((Path(d)/"target").exists())
    def test_lock_recipe(self):
        script=(HERE/"build-ci.sh").read_text()
        for v in stage.LOCK.values():self.assertIn(v["sha256"],script)
        self.assertIn("--target lomiri-launcher",script)
        self.assertIn("--target dispatcher",script)
        self.assertIn("LAL_NATIVE_GIR_IMPORT_PASS_ONLY",script)
        self.assertIn("SERVICES_NOT_BUILT",script)

if __name__=="__main__":unittest.main()
