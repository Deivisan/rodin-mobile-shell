#!/usr/bin/env python3
"""Offline host gate: point at extracted hardware/rodin of contract 4d75332."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

contract = Path(sys.argv[1]).resolve()
sys.dont_write_bytecode = True
sys.path.insert(0, str(contract))
import test_export

profile = Path(__file__).resolve().parents[1]
project = runpy.run_path(str(profile/"catacomb-rodin"))["status_projection"]
tests = test_export.TestExport()
try:
    tests.setUp()
    report = tests.run_export()
    assert project(report, report["epoch"], 1100)["text"] == "Wi-Fi · 0%"
    absent = tests.run_export(wifi=lambda: "Not connected.")
    assert project(absent, absent["epoch"], 1100)["text"] == "0%"
    tests.put("sys/class/power_supply/bms/capacity", "")
    lost = tests.run_export(wifi=lambda: "Not connected.")
    assert not project(lost, lost["epoch"], 1100)["text"]
    tests.put("run/rodin-boot-tag", "wrong")
    mismatch = tests.run_export()
    assert not project(mismatch, mismatch["epoch"], 1100)["text"]
finally:
    tests.doCleanups()

with tempfile.TemporaryDirectory() as temp:
    stage=Path(temp)/"stage"
    subprocess.run(["make","-s","stage",f"DESTDIR={stage}"], cwd=profile, check=True)
    import shutil
    shutil.copytree(contract, stage/"usr/share/rodin-host-capabilities")
    # Real installed exporter against actual cloud files. On this *non-Rodin*
    # host it must return no indicators, not whatever battery/network exists.
    r=subprocess.check_output([stage/"usr/bin/catacomb-rodin","status"], text=True)
    assert json.loads(r) == {"text":"","tooltip":"","class":"unavailable"}
print("4 contract-derived fixture cases and 1 staged live non-Rodin CLI case passed")
