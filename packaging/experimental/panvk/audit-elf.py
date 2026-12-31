#!/usr/bin/env python3
"""Read an ARM64 ICD with binutils, never dlopen or run ldd on it."""
import hashlib, json, re, subprocess, sys
from pathlib import Path

# Specific indicators in upstream MTK control paths. Do not reject legitimate
# read-only libdrm/WSI enumeration of other sysfs nodes.
FORBIDDEN = (b"panvk-kbase-powerd", b"PANVK_KBASE_POWERD", b"PANVK_KBASE_MTK_BOOST",
             b"PANVK_KBASE_OPP_TABLE", b"PANVK_KBASE_DDR_BOOST",
             b"custom_boost_gpu_freq", b"/proc/gpufreqv2", b"/sys/kernel/ged/",
             b"/proc/ged/", b"scaling_min_freq", b"scaling_max_freq")
def inspect(p):
    def read(*args):
        return subprocess.check_output(["readelf", "-W", *args, str(p)], text=True)
    elf, dynamic, symbols, ver = [read(x) for x in ("-h", "-d", "--dyn-syms", "--version-info")]
    content = p.read_bytes()
    needed = re.findall(r"NEEDED.*?\[(.*?)\]", dynamic)
    glibc = re.findall(r"\bGLIBC_(\d+\.\d+)\b", ver)
    errors = []
    if not (re.search(r"Machine:\s+AArch64", elf) and "ELF64" in elf and
            "little endian" in elf and re.search(r"Type:\s+DYN", elf)):
        errors.append("not little-endian AArch64 ELF64 DYN")
    for sym in ("vk_icdGetInstanceProcAddr","vk_icdNegotiateLoaderICDInterfaceVersion"):
        if not any(sym == line.split()[-1] and " UND " not in line
                   for line in symbols.splitlines() if line.split()):
            errors.append("missing ICD export " + sym)
    for s in FORBIDDEN:
        if s in content:
            errors.append("power policy marker: " + s.decode())
    for lib in needed:
        if re.search(r"^lib(?:X|xcb|xshm|LLVM|android|mali|EGL|GLES|GLX)",lib):
            errors.append("out-of-scope dependency: " + lib)
    if "(RPATH)" in dynamic or "(RUNPATH)" in dynamic:
        errors.append("contains build/runtime search path")
    return {"sha256":hashlib.sha256(content).hexdigest(), "needed":needed,
            "max_glibc_symbol":max(glibc,key=lambda v:tuple(map(int,v.split(".")))) if glibc else None,
            "errors":errors, "method":"readelf/byte scan only; no GPU or loader execution"}
if __name__ == "__main__":
    report=inspect(Path(sys.argv[1])); print(json.dumps(report,indent=2))
    sys.exit(bool(report["errors"]))
