#!/usr/bin/env python3
"""Stage only Android 13's opt-in LMKD experiment; never modify an existing checkout."""
from __future__ import annotations
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys

PIN = "f0efa130377e7e067e203e66c17d8ef87b9e6768"
SRC = "5f6e31ed4217f279919c325ad7e522f3f966566b29c000a538dabd638e616563"
BP = "e98b5b313461c7df27fa16ee47ed87fa6fc059ce470d581d3654697483cd12c6"
UP_PATCH = "8ea00be66473202315ded8f8987bc484084dd6169e0d50884ad7056dee83ab4d"
COMBINED = "068aff8427f1ca7ee69bf0a7efc24d3342c8e51c76dfa274212c11eafdfc2968"
HEADER_PINS = {
    'memcg-monitor.h': '8e37d52e44d28ca8303acaf8fe3b7ca1e805d4c20a30fd0bd2c1ab4b989afd13',
    'memcg-events.h': 'baea7b4b06f3bc09e24d927abaae4e8a18cbdee179ffc1b8b12a10af07ac9b43',
}
BP_OUT = "c59838ca7117d1922b5e4a8a9ad63d1a5ce9cd478164a6f7074beaaa80fb93a6"
HERE = Path(__file__).resolve().parent

def digest(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def check(ok: bool, err: str) -> None:
    if not ok:
        raise ValueError(err)

def stage(source: Path, patch: Path, out: Path) -> None:
    source, patch, out = source.resolve(), patch.resolve(), out.absolute()
    check(source.is_dir() and out.parent.is_dir() and not out.exists() and not out.is_symlink(), "output must be new")
    check(not out.resolve().is_relative_to(source), "destination must be outside the input checkout")
    check(digest(patch) == UP_PATCH,"upstream Waydroid EPOLLHUP patch mismatch")
    subprocess.run(["git","-C",source,"cat-file","-e",PIN+"^{commit}"],check=True)
    # Read only the content from the pinned commit, not any working-tree edits.
    # Avoid carrying untracked files, hooks, .git, generic patches, or artifacts.
    raw=subprocess.check_output(["git","-C",source,"ls-tree","-r","-z",PIN])
    files=[]
    for entry in raw.rstrip(b"\0").split(b"\0"):
        meta,path=entry.split(b"\t",1)
        mode,kind,oid=meta.decode().split()
        rel=Path(path.decode())
        # A formatting-only symlink points outside the Android module. It
        # is not a build input; don't materialize external links in this tree.
        if (mode,kind,oid,rel.as_posix())==("120000","blob","973b2fabde4eb62d0dc75e424a262e37c9103161",".clang-format"):
            continue
        check(mode in ("100644","100755") and kind=="blob" and not rel.is_absolute()
              and ".." not in rel.parts and ".git" not in rel.parts,"unexpected source entry")
        files.append((mode,oid,rel))
    # mkdir(exist_ok=False) ensures a competing caller cannot lose its checkout.
    out.mkdir(mode=0o700)
    try:
        for mode,oid,rel in files:
            dst=out/rel; dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_bytes(subprocess.check_output(["git","-C",source,"cat-file","blob",oid]))
            dst.chmod(int(mode,8)&0o777)
        cpp,bp=out/"lmkd.cpp",out/"Android.bp"
        check(digest(cpp)==SRC and digest(bp)==BP,"unexpected LMKD source/build file")
        # git apply from a nested real repo may silently skip paths; applying
        # in a standalone private data tree plus the final hash rejects that.
        for diff in (patch,HERE/"lmkd-private-memcg-v2.patch"):
            for args in (["--check"],[]):
                subprocess.run(["git","-c","apply.whitespace=error-all","apply",*args,str(diff)],
                               cwd=out,env={"PATH":"/usr/bin:/bin","GIT_CEILING_DIRECTORIES":str(out.parent)},check=True)
        check(digest(cpp)==COMBINED,"patch result differs")
        for h, pin in HEADER_PINS.items():
            shutil.copyfile(HERE/h,out/h)
            check(digest(out/h)==pin,"monitor source differs: "+h)
        text=bp.read_text()
        needle='        "-DLMKD_TRACE_KILLS"'
        check(text.count(needle)==1,"unexpected module flags")
        bp.write_text(text.replace(needle,'        "-DRODIN_LMKD_MEMCG2_LOCAL",\n'+needle))
        check(digest(bp)==BP_OUT,"Soong module differs")
        print("stage=PASS; module=lmkd; Android=13; arm64_only; source="+PIN)
        print("lmkd.cpp="+digest(cpp)+"; Android.bp="+digest(bp))
        print("original_OTA_unchanged=true; Soong_build=NOT_RUN; boot=NOT_TESTED")
    except BaseException:
        # Only the freshly created staging directory is ours.
        shutil.rmtree(out)
        raise

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path); parser.add_argument("waydroid_epoll_patch",type=Path)
    parser.add_argument("new_output",type=Path)
    a=parser.parse_args()
    try: stage(a.source,a.waydroid_epoll_patch,a.new_output)
    except (OSError,ValueError,subprocess.SubprocessError) as e: sys.exit(str(e))
