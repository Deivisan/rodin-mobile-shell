#!/usr/bin/env python3
"""Read only binutils metadata, never load the ICD. Positive native ABI allowlist."""
import importlib.util
import json
import sys
from pathlib import Path

base_path = Path(__file__).resolve().parent.parent / "panvk/audit-elf.py"
spec = importlib.util.spec_from_file_location("rodin_panvk_audit", base_path)
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
p = Path(sys.argv[1])
report = base.inspect(p)
allowed = {"libdrm.so.2", "libz.so.1", "libzstd.so.1", "libwayland-client.so.0",
           "libudev.so.1", "libexpat.so.1", "libstdc++.so.6", "libm.so.6",
           "libgcc_s.so.1", "libc.so.6", "ld-linux-aarch64.so.1",
           "libpthread.so.0", "libdl.so.2", "librt.so.1"}
for unexpected in sorted(set(report["needed"]) - allowed):
    report["errors"].append("outside native allowlist: " + unexpected)
for marker in (b"libhardware.so", b"libnativewindow.so", b"libui.so",
               b"liblog.so", b"AHardwareBuffer_", b"libandroid-support.so",
               b"/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor",
               b"/dev/mem", b"/dev/mcupm", b"/dev/block/"):
    if marker in p.read_bytes():
        report["errors"].append("Android/power/raw-device marker: " + marker.decode())
if report["max_glibc_symbol"] is None or tuple(map(int, report["max_glibc_symbol"].split("."))) > (2, 43):
    report["errors"].append("GLIBC newer than Rodin's recorded 2.43")
print(json.dumps(report, indent=2))
sys.exit(bool(report["errors"]))
