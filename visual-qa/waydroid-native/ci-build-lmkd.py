#!/usr/bin/env python3
"""Single-target build on an already prepared disposable SDK33 Waydroid cloud tree.

No repo sync, installer, deployment, kernel changes, device access or CI dispatch.
The manifest lock is supplied by the CI operator from the reviewed public inputs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import runpy
import shutil
import subprocess
import sys
import tempfile

from local_lmkd_pilot import elf

HERE = Path(__file__).resolve().parent
# Reuse constants from the exact existing stager; filename is intentionally
# hyphenated, so a normal import would not resolve.
STAGER = runpy.run_path(str(HERE / "stage-lmkd.py"))
PIN, SRC, BP, COMBINED, BP_OUT, HEADER_PINS = (
    STAGER[name] for name in ("PIN", "SRC", "BP", "COMBINED", "BP_OUT", "HEADER_PINS"))
EXPECTED_NEEDED = {
    "libcutils.so", "liblog.so", "libprocessgroup.so", "libpsi.so",
    "libc++.so", "libc.so", "libm.so", "libdl.so",
}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def regular(path):
    return path.is_file() and not path.is_symlink() and path.resolve() == path


def run(cmd, *, cwd=None, capture=False, env=None, stdout=None):
    return subprocess.run(cmd, cwd=cwd, check=True, text=True, env=env,
                          stdout=subprocess.PIPE if capture else stdout,
                          stderr=None).stdout


def audit_elf(path):
    """Inspect actual linked candidate without executing/loading any ELF."""
    need(regular(path) and 0 < path.stat().st_size <= 8 * 1024 * 1024,
         "missing_or_invalid_installed_output")
    result = elf(path.read_bytes())  # exact #146 structure + backend markers
    report = run(["readelf", "-W", "-h", "-l", "-d", "-n", path], capture=True,
                 env={**os.environ, "LC_ALL": "C"})
    needed = set(re.findall(r"\(NEEDED\).*?\[([^\]]+)\]", report))
    # libpsi may disappear when Soong/linker discards the unused stock path;
    # permit removal of known optional dependencies only, never new SONAMEs.
    essential = {"libcutils.so", "liblog.so", "libprocessgroup.so", "libc++.so", "libc.so"}
    need(essential <= needed <= EXPECTED_NEEDED, "private_platform_DSO_set_differs")
    need(not re.search(r"\((?:RPATH|RUNPATH)\)", report), "unexpected_search_path")
    need("GNU_RELRO" in report and
         re.search(r"GNU_STACK\s+.*?\sRW\s", report) is not None,
         "missing_RELRO_or_nonexec_stack")
    # BIND_NOW can appear in DT_FLAGS or DT_FLAGS_1 as NOW.
    need("(BIND_NOW)" in report or
         re.search(r"\((?:FLAGS|FLAGS_1)\).*\b(?:BIND_NOW|NOW)\b", report) is not None,
         "missing_immediate_binding")
    result.update(sha256=digest(path), size=path.stat().st_size,
                  needed=sorted(needed), removed_from_stock=sorted(EXPECTED_NEEDED - needed),
                  guest_DSO_closure="NOT_TESTED",
                  guest_boot="NOT_TESTED")
    return result, report


def build(top, upstream_patch, manifest_sha, output):
    # Explicit gate for a dedicated cloud job; it is not a host-identity attestation.
    need(os.environ.get("RODIN_CLOUD_LMKD") == "1",
         "explicit_disposable_cloud_job_required")
    need(platform.machine() == "x86_64" and os.getuid() != 0,
         "unprivileged_x86_64_linux_worker_required")
    top, upstream_patch, output = top.resolve(), upstream_patch.resolve(), output.absolute()
    need(re.fullmatch(r"[0-9a-f]{64}", manifest_sha) is not None,
         "reviewed_resolved_manifest_sha_required")
    # Repo normally creates build/envsetup.sh as a linkfile into build/make.
    envsetup = top / "build/envsetup.sh"
    need((top / ".repo").is_dir() and envsetup.is_file()
         and envsetup.resolve().is_relative_to(top / "build")
         and (top / "build/soong/soong_ui.bash").is_file()
         and (top / "device/waydroid/waydroid/waydroid_arm64_only").is_dir()
         and (top / "prebuilts/clang/host/linux-x86").is_dir(),
         "prepared_Waydroid_SDK33_Soong_checkout_required_not_NDK")
    need(shutil.which("repo") and shutil.which("readelf"),
         "repo_and_readelf_required")
    need(output.parent.is_dir() and output.parent.resolve() == output.parent
         and not output.exists() and not output.is_symlink()
         and not output.is_relative_to(top), "new_output_outside_android_tree_required")
    module = top / "system/memory/lmkd"
    need(module.is_dir() and module.resolve() == module, "missing_pinned_module")
    need(run(["git", "-C", module, "rev-parse", "HEAD"], capture=True).strip() == PIN
         and not run(["git", "-C", module, "status", "--porcelain", "--untracked-files=normal"],
                     capture=True).strip(), "module_must_be_clean_at_unpatched_pin")
    need(regular(module / "lmkd.cpp") and regular(module / "Android.bp") and
         digest(module / "lmkd.cpp") == SRC and digest(module / "Android.bp") == BP,
         "unexpected_LMKD_checkout")
    need(all(not (module / h).exists() and not (module / h).is_symlink()
             for h in HEADER_PINS), "monitor_headers_already_present")
    # Only build/output products from this prepared dedicated tree are accepted.
    out_dir = top / "out"
    need(not out_dir.is_symlink() and out_dir.resolve() == out_dir,
         "out_must_be_local_to_disposable_tree")
    output.mkdir(mode=0o700)
    stage = output / "staged-source"
    # Capture the resolved Git tree BEFORE the patch. Ensure corresponding source
    # commits have no local dirty changes, lest repo manifest -r omit patches.
    with tempfile.TemporaryDirectory(prefix="manifest-", dir=output) as tmp:
        actual_manifest = Path(tmp) / "manifest.xml"
        run(["repo", "manifest", "-r", "-o", actual_manifest], cwd=top)
        need(digest(actual_manifest) == manifest_sha, "resolved_manifest_sha_mismatch")
        run(["repo", "forall", "-e", "-c",
             'out=$(git --no-optional-locks status --porcelain --untracked-files=normal) && test -z "$out"'],
            cwd=top)
    # Never package the manifest raw text; only the hash is shared. The operator
    # supplies a clean, reviewed PUBLIC resolved manifest and source checkout.
    with (output / "stage.log").open("w") as log:
        run([sys.executable, HERE / "stage-lmkd.py", module, upstream_patch, stage],
            stdout=log)
        run([sys.executable, HERE / "test-lmkd-dispatch.py", stage], stdout=log)
    expected = {"lmkd.cpp": COMBINED, "Android.bp": BP_OUT, **HEADER_PINS}
    need(all(digest(stage / name) == sha for name, sha in expected.items()),
         "unexpected_staged_source")
    # A fresh output dir can be expensive; preserve the warmed graph, but do
    # not accept a stale installed LMKD. Move only that generated regular file
    # temporarily; return it after the experiment if one existed.
    installed = out_dir / "target/product/waydroid_arm64_only/system/bin/lmkd"
    need(installed.parent.resolve() == installed.parent and
         not installed.is_symlink(), "unsafe_installed_output")
    # Do not inherit ad-hoc compiler flags, target overrides or toolchain hacks.
    env = {name: os.environ[name] for name in ("HOME", "PATH", "USER", "LOGNAME", "TMPDIR")
           if name in os.environ}
    env.update(OUT_DIR=str(out_dir), LC_ALL="C", PYTHONNOUSERSITE="1")
    saved = {name: (module / name).read_bytes()
             for name in ("lmkd.cpp", "Android.bp")}
    touched = []
    # Temporary file next to the generated output only if there is one.
    old_output = None
    try:
        if installed.exists():
            need(regular(installed) and installed.stat().st_size <= 8 * 1024 * 1024,
                 "refuse_nonregular_previous_build_output")
            with tempfile.NamedTemporaryFile(prefix=".rodin-lmkd-held-", dir=installed.parent,
                                             delete=False) as tmp:
                holding = Path(tmp.name)
            # The placeholder is ours, previous executable only from this tree.
            # If rename fails, never replace the original with the placeholder.
            try:
                os.replace(installed, holding)
            except OSError:
                holding.unlink(missing_ok=True)
                raise
            old_output = holding
        for name, sha in expected.items():
            touched.append(name)
            shutil.copyfile(stage / name, module / name)
            need(digest(module / name) == sha, "overlay_copy_mismatch")
        # Compile only the real Soong target; no images, no Android execution.
        with (output / "build.log").open("w") as log:
            subprocess.run(["bash", "-c", r"""
source build/envsetup.sh || exit 1
lunch lineage_waydroid_arm64_only-userdebug || exit 1
set -eo pipefail
product=$(get_build_var TARGET_PRODUCT)
variant=$(get_build_var TARGET_BUILD_VARIANT)
arch=$(get_build_var TARGET_ARCH)
arch2=$(get_build_var TARGET_2ND_ARCH)
sdk=$(get_build_var PLATFORM_SDK_VERSION)
test "$product" = lineage_waydroid_arm64_only
test "$variant" = userdebug
test "$arch" = arm64
test -z "$arch2"
test "$sdk" = 33
printf '%s\n' 'target=lineage_waydroid_arm64_only-userdebug; SDK=33; arm64 only'
m -j2 lmkd
"""], cwd=top, env=env, check=True, stdout=log, stderr=subprocess.STDOUT)
        result, report = audit_elf(installed)
        need(all(digest(module / name) == sha for name, sha in expected.items()),
             "source_changed_during_build")
        result.update(target="lineage_waydroid_arm64_only-userdebug",
                      sdk=33, source_pin=PIN, source_sha256=expected,
                      resolved_manifest_sha256=manifest_sha, soong_link="PASS",
                      evidence="build.log + readelf.txt; real platform shared_libs",
                      artifact="NOT_FLASHABLE; private guest experiment only")
        data = installed.read_bytes()
        need(hashlib.sha256(data).hexdigest() == result["sha256"], "candidate_readback_mismatch")
    finally:
        for name in reversed(touched):
            path = module / name
            if name in saved:
                path.write_bytes(saved[name])
            else:
                path.unlink(missing_ok=True)
        if old_output is not None:
            os.replace(old_output, installed)
        need(not run(["git", "-C", module, "status", "--porcelain", "--untracked-files=normal"],
                     capture=True).strip(), "LMKD_checkout_not_restored")
    # Commit the candidate only after the module checkout was restored. No
    # system/vendor DSOs or previous build output leave the dedicated tree.
    candidate = output / ("lmkd-" + result["sha256"] + ".elf")
    candidate.write_bytes(data)
    candidate.chmod(0o555)
    need(digest(candidate) == result["sha256"], "candidate_copy_mismatch")
    (output / "readelf.txt").write_text(report)
    (output / "receipt.json").write_text(json.dumps(result, indent=2) + "\n")
    print("candidate=SOONG_LINK_PASS; guest_DSO_closure=NOT_TESTED; Android_boot=NOT_TESTED")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("android_top", type=Path)
    parser.add_argument("upstream_epoll_patch", type=Path)
    parser.add_argument("reviewed_manifest_sha256")
    parser.add_argument("new_output", type=Path)
    args = parser.parse_args()
    try:
        build(args.android_top, args.upstream_epoll_patch,
              args.reviewed_manifest_sha256, args.new_output)
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
