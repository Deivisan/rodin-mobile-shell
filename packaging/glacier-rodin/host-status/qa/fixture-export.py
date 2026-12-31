"""Produce the actual 4d75332 contract shape from a temporary host tree, with deliberate negatives."""
import json
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, sys.argv[1])
from test_export import TestExport
import export as canonical

scenario = sys.argv[2]
fixture = TestExport()
fixture.setUp()
try:
    # Match the kernel clock generation of our sandbox, not the fixture's synthetic boot UUID.
    fixture.put("proc/sys/kernel/random/boot_id", Path("/proc/sys/kernel/random/boot_id").read_text())
    report = canonical.sample(canonical.read_json(canonical.ROOT / 'catalog.json'), fixture.root,
                              wifi=lambda: "Connected to 12:34:56:78:9a:bc (on wlan0)")
    rows = report["capabilities"]
    if scenario == "none":
        fixture.put("sys/class/power_supply/bms/capacity", "unreadable")
        report = canonical.sample(canonical.read_json(canonical.ROOT / 'catalog.json'), fixture.root,
                                  wifi=lambda: "Not connected.")
    elif scenario == "value":
        rows["power.battery_level"]["value"] = 100
    elif scenario == "impostor":
        report["identity"]["cohort_tag"] = "other"
    elif scenario == "action":
        report["allows_actions"] = True
    elif scenario == "epoch":
        report["epoch"] = "old boot"
    elif scenario == "stale":
        report["sampled_boottime_ms"] -= 16_000
        report["expires_boottime_ms"] -= 16_000
    elif scenario == "future":
        report["sampled_boottime_ms"] += 20_000
        report["expires_boottime_ms"] += 20_000
    elif scenario == "too-long":
        report["expires_boottime_ms"] += 16_000
    elif scenario == "wrong-source":
        rows["power.battery_level"]["source"] = "MCE:assumed"
        rows["wifi.link"]["source"] = "Ethernet"
    elif scenario == "wrong-value":
        rows["power.battery_level"]["value"] = "0"
        rows["wifi.link"]["value"] = 1
    elif scenario == "percent-range":
        rows["power.battery_level"]["value"] = 101
        rows["wifi.link"]["value"] = False
    elif scenario == "expiry":
        report["expires_boottime_ms"] = report["sampled_boottime_ms"] + 1100
    elif scenario == "oversized":
        print("x" * 150_000)
        sys.exit(0)
    elif scenario == "malformed":
        print("{broken")
        sys.exit(0)
    elif scenario == "timeout":
        time.sleep(4)
    print(json.dumps(report))
finally:
    fixture.doCleanups()
if scenario == "exit-error":
    sys.exit(1)
