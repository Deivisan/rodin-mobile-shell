#!/usr/bin/env python3
"""Offline component stage for the pinned Omarchy-Rodin #150 + Quickshell CI.
No mount, /usr install, package-manager transaction, running ELF, device or network.
The output is never a boot/login-ready runtime and never writes profile/ACTIVE.
"""
import argparse, hashlib, io, json, os, pathlib, posixpath, shutil, stat, subprocess, tarfile, tempfile, zipfile

P=pathlib.Path
PINS={
    "profile":"59a8efd855f466916d130dc90a5b05ec56826f301c213249cba3d7bf15dc46eb",
    "quickshell_zip":"30f791451c4874d52f2b082fd1425a6768baefb0a55f68dc4fdcb3219fea79c2",
    "hyprland_zip":"6696ef5c7d1d1a0df55d71db93e145a28db004bdd1dc07596dd96c9066db4e85",
    "combined_erofs":"856cd0d6e528ee04633c2f5890b0761247bdb63891b9e03a7b0e2e06d3041b00",
    "plasma_erofs":"4b39545b680aa2821ee03d27cfa3ad4d4daed5aef98257faad90103fdac8cc66",
}
QS_PREFIX="opt/quickshell-rodin-0.3.2-qt6.12.1"
QS_TAR="quickshell-rodin-aarch64.tar.zst"
QS_TAR_SHA="2dcc525532f7cf4a17182729ca555879ecdd484d7c314531e70e4377ab1a6199"
QS_BIN_SHA="d67f23fa630564bda11d042b9725bf03fdbb1dfb1e26b99260cda1303184e393"
HYPR_TAR="omarchy-nested-aarch64.tar.zst"
HYPR_TAR_SHA="4939437ece271396178fd07e8bbb262701c26f1687481107f51d1d5747367947"
HYPR_BIN_SHA="3ddcd664c9e2877d9c988dab62cef0cb3d852b4acefc844a38b4ed796ec50b0b"
AQ_SHA="76a7a1b1226d7d1b2ae394bad8ac35566cc70207951db511145e3c121740c467"
DONOR="3887f8cd7439cd27974d2e0999fe1da9c1183869"
PROFILE_PATH="usr/share/Omarchy-Rodin"
QT_VERSIONS="qt6-base 6.12.1-2\nqt6-declarative 6.12.1-1\nqt6-shadertools 6.12.1-1\nqt6-svg 6.12.1-1\nqt6-wayland 6.12.1-1\n"

def sha(b):return hashlib.sha256(b).hexdigest()
def hash_file(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def fixed(p,key):
    require(p.is_file() and not p.is_symlink(),f"{key}: expected a regular file")
    require(hash_file(p)==PINS[key],f"{key}: pinned SHA-256 mismatch")
def digest_matches(b,expected,msg):
    require(sha(b)==expected,msg)
def safe_name(s):
    p=pathlib.PurePosixPath(s)
    require(not p.is_absolute() and str(p) not in (".","") and ".." not in p.parts,
            f"unsafe archive path: {s}")
    return str(p)
def same_dir(raw,root):
    r=(root/raw).resolve(strict=True)
    require(r.is_relative_to(root.resolve()) and r.is_file(),f"unsafe input path: {raw}")
    return r
def tar_from_zst(b):
    # Artifacts have exact pre-checked digests and are small. No network/tool fetching.
    return tarfile.open(fileobj=io.BytesIO(subprocess.check_output(["zstd","-q","-d","-c"],input=b)),mode="r:")
def manifest(b):
    rows={}
    for line in b.decode().splitlines():
        hash_,name=line.split(maxsplit=1)
        name=safe_name(name.removeprefix("./"))
        require(name not in rows and len(hash_)==64 and all(c in "0123456789abcdef" for c in hash_),f"bad SHA row: {name}")
        rows[name]=hash_
    return rows
def check_zip(z,pin):
    fixed(z,pin)
    f=zipfile.ZipFile(z)
    paths=[safe_name(n) for n in f.namelist()]
    require(len(set(paths))==len(paths) and f.testzip() is None,"bad/duplicate ZIP")
    return f
def tar_map(t):
    d={}
    for m in t.getmembers():
        n=safe_name(m.name)
        require(n==m.name.rstrip("/") and n not in d and (m.isfile() or m.isdir() or m.issym()),f"unsupported/duplicate tar member {m.name}")
        require(not m.mode&0o7000,f"privileged mode: {m.name}")
        d[n]=m
    # Explicitly forbid files whose ancestor is a symlink or other non-directory.
    for n in d:
        for ancestor in pathlib.PurePosixPath(n).parents:
            a=str(ancestor)
            require(a not in d or d[a].isdir(),f"non-directory ancestor: {n}")
    return d
def contents(t,m):
    require(m.isfile(),f"not a regular file: {m.name}")
    return t.extractfile(m).read()
def unpack(t,d,target,selected,allowed_links):
    for n in selected:
        m=d[n]
        require(not m.isdir(),f"unexpected selectable directory: {n}")
        p=target/n
        p.parent.mkdir(parents=True,exist_ok=True)
        require(not p.exists() and not p.is_symlink(),f"output exists: {n}")
        if m.isfile():
            p.write_bytes(contents(t,m))
            p.chmod(m.mode&0o777)
        else:
            require(allowed_links.get(n)==m.linkname,f"unexpected symlink: {n}")
            p.symlink_to(m.linkname)
def elf_arm(b):
    # ELF64 LSB with EM_AARCH64, verified without executing target code.
    require(len(b)>=64 and b[:6]==b"\x7fELF\x02\x01" and int.from_bytes(b[18:20],"little")==183,"ELF is not AArch64 ELF64 LE")
def read_profile(pkg,out):
    fixed(pkg,"profile")
    with tar_from_zst(pkg.read_bytes()) as t:
        d=tar_map(t)
        info=contents(t,d[".PKGINFO"]).decode()
        require("pkgname = omarchy-rodin\n" in info and "pkgver = 0.1.0-17\n" in info and "arch = any\n" in info,"wrong package")
        files=[n for n,m in d.items() if n.startswith(PROFILE_PATH+"/") and m.isfile()]
        require(len(files)==25,"unexpected profile payload file count")
        unpack(t,d,out,files,{})
    return out/PROFILE_PATH
def read_qs(z,out):
    with check_zip(z,"quickshell_zip") as f:
        for n,h in manifest(f.read("SHA256SUMS")).items():digest_matches(f.read(n),h,f"QS ZIP inner SHA mismatch: {n}")
        q=json.loads(f.read("qml-receipt.json"))
        require(q["compiler"]=="qmlcachegen 6.12.1" and q["upstream_revision"]==DONOR and q["pinned_sources"]==len(q["qml_files"])==20 and q["scope"]=="offline/host","QML receipt mismatch")
        require(f.read("qt-versions.txt").decode()==QT_VERSIONS,"wrong Qt ABI receipt")
        require(b"rc=0" in f.read("compatibility.txt") and b"not found" not in f.read("ldd.txt") and b"undefined symbol" not in f.read("ldd.txt"),"failed runner compatibility/ldd")
        require(b"recipe_commit=7bf0d808a9e7f7e3c5b29f0c31fd1760baca67e0\n" in f.read("sources.txt"),"QS recipe provenance mismatch")
        blob=f.read(QS_TAR)
        digest_matches(blob,QS_TAR_SHA,"QS tar SHA mismatch")
        with tar_from_zst(blob) as t:
            d=tar_map(t)
            require(all(n=="opt" or n==QS_PREFIX or n.startswith(QS_PREFIX+"/") for n in d),"QS outside private prefix")
            actual={n:sha(contents(t,m)) for n,m in d.items() if m.isfile()}
            require(actual==manifest(f.read("payload-sha256.txt")) and len(actual)==77,"QS payload manifest mismatch")
            b=contents(t,d[QS_PREFIX+"/bin/quickshell"])
            digest_matches(b,QS_BIN_SHA,"QS ELF SHA mismatch");elf_arm(b)
            unpack(t,d,out,[n for n,m in d.items() if not m.isdir()],{QS_PREFIX+"/bin/qs":"/"+QS_PREFIX+"/bin/quickshell"})
        return q
def read_hypr(z,out):
    with check_zip(z,"hyprland_zip") as f:
        bz=f.read(HYPR_TAR);digest_matches(bz,HYPR_TAR_SHA,"Hypr/AQ tar SHA mismatch")
        with tar_from_zst(bz) as t:
            d=tar_map(t)
            regular={n:sha(contents(t,m)) for n,m in d.items() if m.isfile() and n.startswith("usr/")}
            require(regular==manifest(contents(t,d["SHA256SUMS"]))=={"usr/bin/Hyprland":HYPR_BIN_SHA,"usr/lib/libaquamarine.so.0.16.0":AQ_SHA},"Hypr/AQ payload hash mismatch")
            for n in regular:elf_arm(contents(t,d[n]))
            # 'usr/' is only beneath our new candidate directory (never host /usr).
            selected=[n for n,m in d.items() if n.startswith("usr/") and not m.isdir()]
            unpack(t,d,out,selected,{"usr/lib/libaquamarine.so":"libaquamarine.so.15","usr/lib/libaquamarine.so.15":"libaquamarine.so.0.16.0"})
            require(contents(t,d["sources.txt"])==f.read("sources.txt"),"Hypr/AQ source receipt mismatch")
def inspect_layout(profile,qa,manifest_):
    # Planning only. The previous profile/paths whitelist would reject qml/kit,
    # and historical QA may have IPC hooks. Do not create ACTIVE or fake binds.
    rows=[]
    for name,hashes in sorted(manifest_["files"].items()):
        rel=name.removeprefix("overlay/mobile/")
        target=[]
        if rel.startswith("kit/"):target=["qml/"+rel,"modules/OmarchyMobile/"+rel.removeprefix("kit/")]
        elif rel=="settings/shell.qml":target=[rel]
        elif "/" not in rel and rel.endswith(".qml"):target=["qml/"+rel]
        # Python helpers, Wisp/Keyboard and donor adapter files are deliberately
        # unresolved: replacing seed/bin scripts solely by basename is unsafe.
        old=[]
        if qa:
            for dst in target:
                p=qa/dst
                if p.exists() and not p.is_symlink() and p.is_file() and p.resolve().is_relative_to(qa.resolve()):
                    h=hash_file(p)
                    state="raw-donor-equal" if h==hashes["upstream_sha256"] else "profile-equal" if h==hashes["profile_sha256"] else "different-qa-review"
                    old.append({"path":dst,"sha256":h,"state":state})
                else:old.append({"path":dst,"state":"absent-or-untrusted"})
        rows.append({"source":name,"sha256":hashes["profile_sha256"],"possible_qa_targets":target,"legacy_observations":old,
                     "state":"REVIEW_REQUIRED" if target else "ADAPTER_MAPPING_REQUIRED"})
    return rows

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for flag in ("profile","quickshell-zip","hyprland-zip","donor","out"):
        ap.add_argument("--"+flag,type=P,required=True)
    for flag in ("combined-erofs","plasma-erofs","legacy-qa"):
        ap.add_argument("--"+flag,type=P)
    a=ap.parse_args()
    require(not a.out.exists() and not a.out.is_symlink(),"output already exists; choose a new directory")
    require(a.out.parent.is_dir(),"output parent absent")
    require(a.donor.is_dir(),"donor input absent")
    require(os.geteuid()!=0,"assembler must run as an unprivileged user")
    destination=a.out.resolve()
    for protected in ("/usr","/etc","/opt","/bin","/lib","/boot","/dev","/sys","/proc","/run"):
        require(not destination.is_relative_to(P(protected)),"output must be a private new directory")
    for source_dir in (a.donor,a.legacy_qa):
        if source_dir:
            require(not destination.is_relative_to(source_dir.resolve()),"output must not be inside legacy/donor source")
    if a.legacy_qa:
        require(a.legacy_qa.is_dir() and not a.legacy_qa.is_symlink(),"legacy QA directory absent")
    # Compare input hashes both before and after staging. EROFS never unpacked,
    # mounted, copied, edited, or executed by this assembler.
    inputs={k:p for k,p in (("profile",a.profile),("quickshell_zip",a.quickshell_zip),("hyprland_zip",a.hyprland_zip),
                           ("combined_erofs",a.combined_erofs),("plasma_erofs",a.plasma_erofs)) if p}
    for key,p in inputs.items():fixed(p,key)
    with tempfile.TemporaryDirectory(prefix=".rodin-stage-",dir=a.out.parent) as temp:
        root=P(temp)
        base=read_profile(a.profile,root/"profile-package")
        m=json.loads((base/"sources.json").read_text())
        require(m["revision"]==DONOR,"wrong profile donor")
        for n,h in m["files"].items():require(hash_file(same_dir(n,a.donor))==h["upstream_sha256"],f"mismatched donor: {n}")
        profile=root/"profile-source"
        subprocess.run(["python3","-B",str(base/"prepare.py"),str(a.donor),str(profile)],check=True)
        for n,h in m["files"].items():require(hash_file(same_dir(n,profile))==h["profile_sha256"],f"mismatched output: {n}")
        q=read_qs(a.quickshell_zip,root/"quickshell-candidate")
        require(sorted(q["qml_files"])==sorted(n for n in m["files"] if n.endswith(".qml")),"CI QML source set differs")
        read_hypr(a.hyprland_zip,root/"hyprland-candidate")
        # ci receipt validates ELF/Qt of the CI runner, not target compatibility.
        receipt={"scope":"OFFLINE_COMPONENTS_ONLY_NOT_A_SESSION",
                 "inputs":PINS,"validated_inputs":sorted(inputs),"missing_erofs":[n for n in ("combined_erofs","plasma_erofs") if n not in inputs],
                 "qml":{"files":q["qml_files"],"source_hashes_checked":True,"ci_bytecode":"6.12.1","runtime_imports":"NOT_TESTED"},
                 "private_paths":{"quickshell":"quickshell-candidate/"+QS_PREFIX+"/bin/quickshell","hyprland":"hyprland-candidate/usr/bin/Hyprland","aquamarine":"hyprland-candidate/usr/lib"},
                 "legacy_qa_layout":inspect_layout(profile,a.legacy_qa,m),"activation":"BLOCKED: no complete private-root mapping; no profile/ACTIVE; no executable run",
                 "required_next":["resolve all QA mapping rows; review IPC hook deltas","bind Quickshell candidate privately; use explicit path, never stock quickshell","re-run --private-check-compat and ldd in actual isolated ARM64 root; candidate Aquamarine resolution required","physical test authorized separately; no mi_display"]}
        (root/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
        for key,p in inputs.items():fixed(p,key)
        # Claim only a brand-new output. If already present, fail without touching it.
        a.out.mkdir(exist_ok=False)
        for p in root.iterdir():p.rename(a.out/p.name)
    print(json.dumps({"state":receipt["scope"],"out":str(a.out),"qml":20,"erofs_verified":len(inputs)-3,"activation":"BLOCKED"}))
if __name__=="__main__":
    main()
