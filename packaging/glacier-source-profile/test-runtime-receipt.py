import importlib.util
import json
from pathlib import Path
import unittest

p=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("receipt", p/"check-runtime-receipt.py")
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
lock=json.loads((p/"runtime-ownership.json").read_bytes())


class Receipt(unittest.TestCase):
    def test_exact_subset_never_authorizes_runtime(self):
        packages={n:lock["alarm_candidates"][n]["version"] for n in m.NECESSARY}
        packages.update({"mesa-kbase-provider":"1","rodin-libglvnd":"1"})
        def check():
            return m.evaluate("\n".join(f"{n} {v}" for n,v in packages.items()),lock)
        good=check()
        self.assertEqual(good["candidate_package_lock"],"MATCH")
        self.assertFalse(good["launch_allowed"])
        self.assertEqual(good["runtime"],"NOT_BUILT")
        packages["qt6-base"]="6.11.0"
        self.assertEqual(check()["candidate_package_lock"],"BLOCKED")
        packages["qt6-base"]=lock["alarm_candidates"]["qt6-base"]["version"]
        packages["mesa"]="stock"
        self.assertEqual(check()["candidate_package_lock"],"BLOCKED")
        packages.pop("mesa")
        packages.pop("rodin-libglvnd")
        self.assertEqual(check()["candidate_package_lock"],"BLOCKED")

    def test_duplicates_fail_closed(self):
        with self.assertRaises(ValueError):
            m.evaluate("qt6-base 1\nqt6-base 2\n",lock)

if __name__ == "__main__":unittest.main()
