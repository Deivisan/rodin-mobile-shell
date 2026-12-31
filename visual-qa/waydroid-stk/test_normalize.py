import tempfile
import unittest
from pathlib import Path
import normalize


class FixtureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def file(self, name, text):
        p = self.root / name
        p.write_text(text)
        return p

    def test_app_loop(self):
        p = self.file("cpu.csv", '# "Main loop(1)",    "Update race(2)",\n0, 0,\n15000, 2000,\n22000, 3000,\n')
        rpt = self.file("perf.csv", "Total frame count, Total profiling time (ms),\n2,37,\n\nSteady FPS, Mostly stable FPS, Typical FPS,\n45,45,60,\n\nGraphics parameters, Resolution width, Resolution height, Render resolution,\nValues, 1280, 720, 1,\n")
        frames, meta = normalize.stk_profile(p, rpt)
        self.assertEqual(frames, [15, 22])
        self.assertEqual(meta["source"], "stk_main_loop_cpu0")
        rpt.write_text(rpt.read_text().replace("2,37,", "3,37,"))
        with self.assertRaisesRegex(ValueError, "disagree"):
            normalize.stk_profile(p, rpt)

    def test_no_fake_present_fences(self):
        p = self.file("sf.txt", "16666666\n0 0 0\n1 9223372036854775807 1\n")
        with self.assertRaisesRegex(ValueError, "insufficient"):
            normalize.parse_latency(p)

    def test_present_merge(self):
        a = self.file("a.txt", "16666666\n1 1000000 99\n2 17000000 99\n")
        b = self.file("b.txt", "16666666\n2 17000000 99\n3 34000000 99\n")
        c = self.file("c.txt", "16666666\n3 34000000 99\n4 50000000 99\n")
        frames, meta = normalize.sf_series([a, b, c], 1000000, 50000000)
        self.assertEqual(frames, [16, 17, 16])
        self.assertEqual(meta["source"], "sf_guest_layer_actual_present")
        with self.assertRaisesRegex(ValueError, "overlap"):
            normalize.sf_series([a, c], 1000000, 50000000)

    def test_refresh_change_blocks(self):
        a = self.file("a.txt", "16666666\n1 1 1\n2 2 2\n")
        b = self.file("b.txt", "8333333\n2 2 2\n3 3 3\n")
        with self.assertRaisesRegex(ValueError, "refresh"):
            normalize.sf_series([a, b], 1, 3)


if __name__ == "__main__":
    unittest.main()
