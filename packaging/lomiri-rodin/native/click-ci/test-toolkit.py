import importlib.util
from pathlib import Path
import re
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("toolkit",HERE/"check-toolkit.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Toolkit(unittest.TestCase):
    def test_strict_versions(self):
        exact={n:r["version"] for n,r in m.LOCK["toolkit"].items()}
        def lines(packages):return "\n".join(f"{n} {v}" for n,v in packages.items())
        self.assertFalse(m.errors(lines(exact)))
        exact["vala"]="unlocked"
        self.assertTrue(any(x.startswith("vala:") for x in m.errors(lines(exact))))
        exact.pop("dbus")
        self.assertTrue(any(x.startswith("dbus:") for x in m.errors(lines(exact))))
        with self.assertRaises(ValueError):m.errors("vala 1\nvala 2")
    def test_recipe_has_exact_toolkit(self):
        script=(HERE/"build-ci.sh").read_text()
        names=re.search(r"toolkit=\((.*?)\)",script,re.S).group(1).split()
        self.assertEqual(set(names),set(m.LOCK["toolkit"]))
        self.assertIn("make -j2 -C lib/click",script)
        self.assertIn("CLICK_GIR_NATIVE_TYPE_REGISTRATION_PASS",script)
if __name__=="__main__": unittest.main()
