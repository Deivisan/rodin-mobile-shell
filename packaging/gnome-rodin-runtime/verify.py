#!/usr/bin/env python3
"""Verify makepkg bytes and solve real Rodin ALPM closure in a disposable DB."""
import argparse
import json
import hashlib
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from prepare import (REPO, VERSION, RELEASE, PROFILE_SHA, STOCK, digest, expand_zstd,
                     pkginfo, read_members, check)


def verify_runtime(runtime, receipt, work):
    with tarfile.open(expand_zstd(runtime,work)) as t:
        members=read_members(t,package=True)
        files={}
        check(all(m.uid==0 and m.gid==0 for m in members.values()),"runtime package ownership is not root:root")
        for name,m in members.items():
            if name.startswith("usr/") and m.issym():
                files[name]={"link":m.linkname}
            elif name.startswith("usr/") and m.isfile():
                with t.extractfile(m) as stream:
                    files[name]={"sha256":hashlib.file_digest(stream,"sha256").hexdigest(),
                                 "mode":m.mode&0o777}
        check(files==receipt["files"], "ALPM runtime differs from audited CI file bytes/modes")
        info=pkginfo(t)
        check(info.get("pkgname")==["gnome-rodin-runtime"] and info.get("arch")==["aarch64"] and
              info.get("pkgver")==[VERSION+"-"+RELEASE] and
              set(info.get("depend",[]))==set(receipt["dependencies"]) and
              set(info.get("provides",[]))=={"gnome-shell","mutter","libmutter-51.so=0-64"} and
              set(info.get("conflict",[]))=={"gnome-shell","mutter"} and not info.get("replaces"),
              "wrong runtime ALPM metadata")
    return len(files)


def pkg_archive(p,work):
    return tarfile.open(expand_zstd(p,work)) if p.suffix==".zst" else tarfile.open(p)


def content(t,member):
    with t.extractfile(member) as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def verify_providers(glvnd,mesa,stock,work):
    """Ensure actual existing provider files, not a generated virtual-only fake."""
    glname,glsha=STOCK["libglvnd"]
    donor=stock/glname
    check(digest(donor)==glsha,"wrong official libglvnd donor")
    with pkg_archive(glvnd,work) as pkg,tarfile.open(donor) as upstream:
        info=pkginfo(pkg)
        check(info.get("pkgname")==["rodin-libglvnd"] and info.get("pkgver")==["1.7.1-1"] and
              info.get("arch")==["aarch64"] and info.get("depend")==["libxext"],"wrong GLVND provider")
        expected={m.name:m for m in upstream if m.name.startswith("usr/") and not m.isdir()}
        actual={m.name:m for m in pkg if m.name.startswith("usr/") and not m.isdir()}
        check(expected.keys()==actual.keys(),"GLVND provider file set differs from stock donor")
        for n,m in expected.items():
            a=actual[n]
            if m.issym():
                check(a.issym() and m.linkname==a.linkname,f"GLVND link differs {n}")
            else:
                check(m.isfile() and a.isfile() and content(upstream,m)==content(pkg,a),
                      f"GLVND file differs {n}")
    with pkg_archive(mesa,work) as pkg:
        info=pkginfo(pkg)
        check(info.get("pkgname")==["mesa-kbase-provider"] and info.get("pkgver")==["26.3.0-1"] and
              info.get("arch")==["aarch64"] and "rodin-libglvnd" in info.get("depend",[]) and
              {"mesa=1:26.3.0","opengl-driver","libgbm.so=1-64"}<=set(info.get("provides",[])),
              "wrong mesa-kbase provider")
        sources={
            "usr/share/glvnd/egl_vendor.d/50_mesa-kbase.json":"50_mesa-kbase.json",
            "usr/share/vulkan/icd.d/panfrost_kbase_icd.aarch64.json":"panfrost_kbase_icd.aarch64.json",
            "etc/ld.so.conf.d/rodin-mesa-kbase.conf":"rodin-mesa-kbase.conf",
            ".INSTALL":"mesa-kbase-provider.install",
        }
        actual={m.name:m for m in pkg if not m.isdir() and m.name not in (".PKGINFO",".BUILDINFO",".MTREE")}
        check(actual.keys()==sources.keys(),"unexpected mesa-kbase provider file set")
        for n,src in sources.items():
            check(actual[n].isfile() and content(pkg,actual[n])==digest(REPO/"pkgbuilds/mesa-kbase-provider"/src),
                  f"mesa-kbase config differs {n}")
    return {"rodin-libglvnd":digest(glvnd),"mesa-kbase-provider":digest(mesa)}


def solve(packages,db,work):
    root=work/"root"
    local=work/"db"
    repo=work/"repo"
    cache=work/"cache"
    for p in (root,local/"local",local/"sync",repo,cache):
        p.mkdir(parents=True,exist_ok=True)
    db_hashes={}
    for name in ("core","extra","alarm"):
        src=db/(name+".db")
        check(src.is_file(),f"missing ALARM DB {name}")
        db_hashes[name]=digest(src)
        shutil.copyfile(src,local/"sync"/(name+".db"))
    copied=[]
    for pkg in packages:
        dest=repo/pkg.name
        check(not dest.exists(),f"duplicate ALPM file name {pkg.name}")
        shutil.copyfile(pkg,dest)
        copied.append(str(dest))
    subprocess.run(["repo-add",str(repo/"rodin.db.tar.gz"),*copied],check=True,
                   stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    shutil.copyfile(repo/"rodin.db",local/"sync/rodin.db")
    config=work/"pacman.conf"
    config.write_text(f"""[options]
Architecture = aarch64
RootDir = {root}
DBPath = {local}
CacheDir = {cache}
LogFile = {work/'pacman.log'}
SigLevel = Never
[rodin]
Server = file://{repo}
[core]
Server = file:///unavailable/core
[extra]
Server = file:///unavailable/extra
[alarm]
Server = file:///unavailable/alarm
""")
    plan=subprocess.run(["pacman","--config",str(config),"--noconfirm","-Sp","--print-format","%r %n %v %s",
                         "rodin-libglvnd","mesa-kbase-provider","gnome-rodin-runtime","gnome-rodin-profile"],
                        text=True,capture_output=True)
    if plan.returncode:
        raise ValueError("ALPM refused closure: "+plan.stderr.strip())
    rows=[line.split() for line in plan.stdout.splitlines() if line.strip()]
    check(all(len(row)==4 and row[3].isdigit() for row in rows),"unexpected ALPM plan")
    names={row[1] for row in rows}
    blocked=names&{"mesa","mesa-amber","libglvnd","llvm-libs","gnome-shell","mutter"}
    check(not blocked,f"stock fallback in closure: {sorted(blocked)}")
    check({"rodin-libglvnd","mesa-kbase-provider","gnome-rodin-runtime","gnome-rodin-profile"}<=names,
          "missing exact local providers/candidate")
    selected={row[1]:row[2] for row in rows}
    check(selected["rodin-libglvnd"]=="1.7.1-1" and selected["mesa-kbase-provider"]=="26.3.0-1" and
          selected["gnome-rodin-runtime"]==selected["gnome-rodin-profile"]==VERSION+"-"+RELEASE,
          "closure selected wrong ABI/paired versions")
    check(len(rows)==len(names),"duplicate package names in ALPM plan")
    report={"packages":len(rows),"compressed_bytes":sum(int(r[3]) for r in rows),
            "db_sha256":db_hashes,"plan_sha256":hashlib.sha256(plan.stdout.encode()).hexdigest(),
            "stock_fallback":False,"mode":"ALPM_PRINT_ONLY_EMPTY_ROOT"}
    return report,plan.stdout


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--receipt",type=Path,required=True)
    p.add_argument("--runtime",type=Path,required=True)
    p.add_argument("--profile",type=Path,required=True)
    p.add_argument("--glvnd",type=Path,required=True)
    p.add_argument("--mesa",type=Path,required=True)
    p.add_argument("--donors",type=Path,required=True)
    p.add_argument("--db",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    try:
        rec=json.loads(a.receipt.read_text())
        check(digest(a.profile)==PROFILE_SHA,"profile hash mismatch")
        a.out.mkdir(parents=True,exist_ok=False)
        with tempfile.TemporaryDirectory(prefix="gnome-closure-",dir=a.out) as work:
            w=Path(work)
            files=verify_runtime(a.runtime,rec,w)
            providers=verify_providers(a.glvnd,a.mesa,a.donors,w)
            report,plan=solve([a.runtime,a.profile,a.glvnd,a.mesa],a.db,w)
            report.update(runtime_sha256=digest(a.runtime),profile_sha256=PROFILE_SHA,
                          runtime_files=files,provider_sha256=providers,
                          artifact_sha256=rec["artifact_sha256"],physical="NOT_TESTED")
            (a.out/"ALPM-PLAN.txt").write_text(plan)
            (a.out/"ALPM-RECEIPT.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
            print(json.dumps(report,indent=2))
    except (OSError,ValueError,tarfile.TarError,subprocess.CalledProcessError) as e:
        print(f"ALPM BLOCKED: {e}",file=sys.stderr)
        return 3
    return 0


if __name__=="__main__":
    sys.exit(main())
