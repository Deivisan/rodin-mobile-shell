"""Test the Waybar projection and failure path without exposing sensor fixtures as data."""
import copy
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

PROFILE = Path(__file__).resolve().parents[1]
M = runpy.run_path(str(PROFILE / "catacomb-rodin"))
EPOCH = "test-generation"
HIDDEN = M["HIDDEN_STATUS"]
PROJECT = M["status_projection"]
ROW = {"visible": True, "state": "measured", "catalog_status": "pass",
       "reason": "current_predicates_met"}


def snapshot():
    return {"schema": M["SCHEMA"], "view": "snapshot", "scope": "host-readonly",
            "allows_actions": False, "epoch": EPOCH,
            "identity": {"platform": "arch-native", "codename": "rodin", "soc": "mt6899",
                         "kernel_base": "6.6.166", "cohort_tag": "015870cf3f8a4237"},
            "sampled_boottime_ms": 1000, "expires_boottime_ms": 16000,
            "capabilities": {
                "power.battery_level": {**ROW, "value": 0, "unit": "%",
                                        "source": "power_supply:bms/capacity",
                                        "quality": "provider_reported"},
                "wifi.link": {**ROW, "value": True, "unit": "associated",
                              "source": "nl80211:iw/wlan0/link", "quality": "association_observed"},
                "audio.speaker": {**ROW, "value": 0, "unit": "%"},
                "power.charging": {**ROW, "value": True, "unit": "boolean"}}}


class TestProjection(unittest.TestCase):
    def test_zero_is_a_measurement_not_unknown(self):
        p = PROJECT(snapshot(), EPOCH, 1100)
        self.assertEqual(p["text"], "Wi-Fi · 0%")
        self.assertIn("não prova carga", p["tooltip"])
        self.assertNotIn("audio", p["tooltip"])

    def test_only_real_known_provider_can_show_row(self):
        for key, v in [("value", True), ("value", -1), ("value", 101), ("value", 2.5),
                       ("value", "<span>hack</span>"), ("quality", "fixture"),
                       ("visible", False), ("catalog_status", "partial"),
                       ("source", "power_supply:usb/current_now"),
                       ("reason", "no_current_native_evidence")]:
            report = snapshot()
            report["capabilities"]["power.battery_level"][key] = v
            self.assertEqual(PROJECT(report, EPOCH, 1100)["text"], "Wi-Fi")

    def test_wifi_only_association(self):
        report = snapshot()
        report["capabilities"]["wifi.link"]["value"] = 1
        self.assertEqual(PROJECT(report, EPOCH, 1100)["text"], "0%")
        report["capabilities"].pop("power.battery_level")
        self.assertEqual(PROJECT(report, EPOCH, 1100), HIDDEN)

    def test_replayed_or_other_identity_is_hidden(self):
        for now in (-1, 999, 9001, 16000, 17000):
            self.assertEqual(PROJECT(snapshot(), EPOCH, now), HIDDEN)
        for field, val in [("scope", "fixture"), ("schema", "unknown"), ("epoch", "old"),
                           ("allows_actions", 0), ("view", "cards"), ("expires_boottime_ms", 10**9)]:
            report = snapshot(); report[field] = val
            self.assertEqual(PROJECT(report, EPOCH, 1100), HIDDEN)
        for field in snapshot()["identity"]:
            report = snapshot(); report["identity"][field] = "other"
            self.assertEqual(PROJECT(report, EPOCH, 1100), HIDDEN)

    def test_absent_contract_installed_entry_is_hidden(self):
        with tempfile.TemporaryDirectory() as t:
            stage = Path(t)/"stage"
            subprocess.run(["make","-s","stage",f"DESTDIR={stage}"], cwd=PROFILE, check=True)
            result = subprocess.run([stage/"usr/bin/catacomb-rodin","status"],
                                    text=True, capture_output=True, check=True, timeout=3)
            self.assertEqual(json.loads(result.stdout), HIDDEN)
            self.assertEqual(result.stderr, "")

    def test_failed_or_malformed_exporter_clears_old_text(self):
        for source in ('{"text":"<span>0%</span>"}', '{"epoch":NaN}', '{"epoch":"a","epoch":"b"}'):
            proc = subprocess.CompletedProcess([],0,source,"")
            with patch("subprocess.run", return_value=proc):
                self.assertEqual(M["host_status"](), HIDDEN)
        for exc in (OSError("gone"), subprocess.TimeoutExpired([],1.8)):
            with patch("subprocess.run", side_effect=exc):
                self.assertEqual(M["host_status"](), HIDDEN)
