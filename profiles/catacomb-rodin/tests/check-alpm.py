#!/usr/bin/env python3
"""ALPM transaction PRINT only. All DBs/config are in temp; never -y/-U/-S without -p."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile

ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument("db",type=Path,help="directory with pinned core/extra/alarm/catacomb.db")
ap.add_argument("profile",type=Path)
ap.add_argument("osk",type=Path)
ap.add_argument("host",type=Path,help="real packaged common rodin-host-capabilities")
ap.add_argument("providers",nargs=2,type=Path,help="makepkg --printsrcinfo of actual provider recipes")
args=ap.parse_args()
assert all(p.is_file() for p in (args.profile,args.osk,args.host,*args.providers))

with tempfile.TemporaryDirectory(prefix="catacomb-solver-") as temp:
    root=Path(temp); db=root/"db"; sync=db/"sync"; sync.mkdir(parents=True)
    (db/"local").mkdir(); (root/"empty").mkdir(); (root/"repos").mkdir()
    def call(*cmd,check=True):
        return subprocess.run(cmd,check=check,capture_output=True,text=True,timeout=30)
    for n in ("core","extra","alarm","catacomb"):
        p=args.db/(n+".db"); assert p.is_file()
        (sync/(n+".db")).symlink_to(p.resolve())
    call("repo-add",str(root/"repos/rodin-build.db.tar.gz"),str(args.profile),str(args.osk),str(args.host))
    (sync/"rodin-build.db").symlink_to(root/"repos/rodin-build.db.tar.gz")
    # Metadata model, no binary payload. Actual Arch provider recipes passed by caller.
    with tarfile.open(sync/"rodin-provider-model.db","w:gz") as t:
        models=set()
        for p in args.providers:
            entries={}
            for line in p.read_text().splitlines():
                k,_,v=line.strip().partition(" = ")
                if v:entries.setdefault(k,[]).append(v)
            first=lambda k:entries[k][0]
            name=first("pkgname"); models.add(name)
            version=first("pkgver")+"-"+first("pkgrel")
            fields={"FILENAME":[name+"-"+version+"-aarch64.pkg.tar.zst"],
                    "NAME":[name],"BASE":[first("pkgbase")],"VERSION":[version],
                    "DESC":["SOLVER METADATA ONLY"],"ARCH":["aarch64"],"CSIZE":["0"],"ISIZE":["0"],
                    "DEPENDS":entries.get("depends",[]),"PROVIDES":entries.get("provides",[]),
                    "CONFLICTS":entries.get("conflicts",[])}
            raw="".join("%"+k+"%\n"+"\n".join(v)+"\n\n" for k,v in fields.items() if v).encode()
            info=tarfile.TarInfo(name+"-"+version+"/desc");info.size=len(raw)
            t.addfile(info,io.BytesIO(raw))
        assert models=={"mesa-kbase-provider","rodin-libglvnd"}
    def solve(model):
        conf=root/"pacman.conf"
        names=["rodin-build"]+(["rodin-provider-model"] if model else [])+["catacomb","core","extra","alarm"]
        conf.write_text("[options]\nArchitecture = aarch64\nRootDir = "+str(root/"empty")+
                        "\nDBPath = "+str(db)+"\nCacheDir = "+str(root/"repos")+"\nSigLevel = Never\n"+
                        "".join("["+name+"]\nServer = file://"+str(root/"repos")+"\n" for name in names))
        return call("pacman","--config",str(conf),"-Sp","--print-format","%n %v","catacomb-rodin",check=False)
    valid=solve(True)
    if valid.returncode:
        raise SystemExit(valid.stderr)
    rows=valid.stdout.splitlines()
    names={r.split()[0] for r in rows if r.split()}
    assert not (names&{"mesa","mesa-amber","llvm-libs","libglvnd"}),names
    assert {"mesa-kbase-provider","rodin-libglvnd","catacomb-rodin","wvkbd-rodinbr","fontconfig","freetype2","rodin-host-capabilities"}<=names
    missing=solve(False)
    assert missing.returncode!=0 and "mesa-kbase-provider" in missing.stdout+missing.stderr
    # Explicit negative: real profile/OSK package DB without common package.
    call("repo-add",str(root/"repos/no-host.db.tar.gz"),str(args.profile),str(args.osk))
    (sync/"rodin-build.db").unlink()
    (sync/"rodin-build.db").symlink_to(root/"repos/no-host.db.tar.gz")
    missing_host=solve(True)
    assert missing_host.returncode!=0 and "rodin-host-capabilities" in missing_host.stdout+missing_host.stderr
    print(json.dumps({"plan_rows":len(rows),"plan_sha256":sha256(valid.stdout.encode()).hexdigest(),
                      "stock_graphics_selected":False,"without_provider":"dependency error","without_host":"dependency error",
                      "device_install":False,"provider_runtime":"NOT_TESTED"},sort_keys=True))
