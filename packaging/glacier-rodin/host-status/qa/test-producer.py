#!/usr/bin/env python3
"""Drive the native C++ reader with canonical fixture reports over its real QProcess interface."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

probe, producer = (str(Path(x).resolve()) for x in sys.argv[1:3])
del sys.argv[1:3]
fake = str(Path(__file__).with_name('fixture-export.py'))
UNKNOWN = {"battery": -1, "wifi": False}
READY = {"battery": 0, "wifi": True}


class Contract(unittest.TestCase):
    def run_case(self, case, timeout=450):
        result = subprocess.run([probe, str(timeout), sys.executable, fake, producer, case], check=True, text=True,
                                capture_output=True, timeout=timeout / 1000 + 5)
        return [json.loads(line) for line in result.stdout.splitlines()]

    def test_measured_zero_not_unknown(self):
        self.assertEqual(self.run_case("baseline"), [READY, READY])

    def test_measured_hundred(self):
        assert self.run_case("value")[-1] == {"battery": 100, "wifi": True}

    def test_producer_negative(self):
        self.assertEqual(self.run_case("none"), [UNKNOWN])

    def test_reject_invalid_envelope(self):
        for case in ('impostor', 'action', 'epoch', 'stale', 'future', 'too-long', 'malformed', 'exit-error'):
            with self.subTest(case=case):
                self.assertEqual(self.run_case(case), [UNKNOWN])

    def test_reject_bad_measurements(self):
        for case in ('wrong-source', 'wrong-value', 'percent-range'):
            with self.subTest(case=case):
                self.assertEqual(self.run_case(case), [UNKNOWN])

    def test_process_limit(self):
        self.assertEqual(self.run_case('oversized'), [UNKNOWN])
        self.assertEqual(self.run_case('timeout', 3000), [UNKNOWN])

    def test_expiry_removes_previous_value(self):
        self.assertEqual(self.run_case("expiry", 1850), [READY, UNKNOWN, UNKNOWN])


unittest.main()
