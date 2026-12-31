#!/usr/bin/env python3
"""Convert one exact GNOME-Rodin CI payload into a local ALPM build recipe.

No compilation, installation, stock-file copying, live root or hardware access.
A failed gate never creates a usable runtime PKGBUILD.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RECIPE = "7e611b58c456ddc8ad782f5e65627d6f022a4197"
CI_RUN = 52980658836
CI_ARTIFACT = 18335423541
CI_ZIP_SHA = "57653e6773e5668e95e44ed322e4158c33e31915b70ea87fb32fa110dd726c7d"
PINS = {
    "mutter-mobile": "de2880b1d52ed13ab6db3492738be6cb8d3ca683",
    "gnome-shell-mobile": "a5f4520d6237747c8503a5f018e977dc5b6ada44",
}
VERSION = "51.2.mobile.27.r129"
RELEASE = "1"
PROFILE_SHA = "4e2c7be55f20598b4253b27aa3903293b82e9a0cb0ae76d211a39ea587c00d44"
STOCK = {
    "gnome-shell": ("gnome-shell-1:51.2-1-aarch64.pkg.tar.xz", "2243b952688cd8e358691a5f9b186681b208fd3d316e5194a89d417848fd1cf0"),
    "mutter": ("mutter-51.2-2-aarch64.pkg.tar.xz", "68e31a266261e4cea3f62b4f00322fbaf10c248cceacd0a890db38438824ec97"),
    "gnome-session": ("gnome-session-51.0-1-aarch64.pkg.tar.xz", "b1bb30c06ef532b10b3bf19122a7911811406b979661e66d773cb2ff1f4d6eb6"),
    "gnome-control-center": ("gnome-control-center-51.2.1-1-aarch64.pkg.tar.xz", "b19fbb825d37cac4e14118f1f5fbec150f91e61fda38b15e9d6c153dba1eb5a7"),
    "libglvnd": ("libglvnd-1.7.1-1-aarch64.pkg.tar.xz", "15c792ef5fa3c937693f8a581f8ced9d9b60710a4fa61bdaa5e5a16b434bee6b"),
}
COPYING_SHA = "8177f97513213526df2cf6184d8ff986c675afb514d4e68a404010521b880643"
PROFILE = {
    "usr/bin/gnome-rodin-display", "usr/bin/gnome-rodin-doctor",
    "usr/share/backgrounds/gnome-rodin/horizonte.svg",
    "usr/share/glib-2.0/schemas/91_gnome_rodin.gschema.override",
    "usr/share/gnome-background-properties/gnome-rodin.xml",
    "usr/share/gnome-rodin/host-capabilities/catalog.json",
    "usr/share/gnome-rodin/host-capabilities/export.py",
    "usr/share/gnome-rodin/host-capabilities/presentation.py",
    "usr/share/wayland-sessions/gnome-rodin.desktop",
}
PROFILE_NOTICE = "usr/share/licenses/gnome-rodin-profile/NOTICE"
# Measured missing paths in historical real ARM64 tar, not runtime code.
MANPAGES = {
    "gnome-shell": {"usr/share/man/man1/gnome-extensions.1.gz", "usr/share/man/man1/gnome-shell.1.gz"},
    "mutter": {"usr/share/man/man1/gdctl.1.gz", "usr/share/man/man1/gnome-service-client.1.gz",
               "usr/share/man/man1/mutter.1.gz"},
}
# Actual external SONAMEs from GNOME-Rodin build #52924494059, prior .27 pin.
# Each maps to an explicit stock dependency or the real Rodin provider. New
# external SONAMEs require review rather than blind matching by filename.
NEEDED_PROVIDER = {
    "ld-linux-aarch64.so.1":"glibc", "libadwaita-1.so.0":"libadwaita",
    "libatk-1.0.so.0":"at-spi2-core","libatk-bridge-2.0.so.0":"at-spi2-core",
    "libcairo.so.2":"cairo","libcanberra.so.0":"libcanberra","libcolord.so.2":"libcolord",
    "libc.so.6":"glibc","libdisplay-info.so.4":"libdisplay-info","libdrm.so.2":"libdrm",
    "libecal-2.0.so.3":"evolution-data-server","libedataserver-1.2.so.28":"evolution-data-server",
    "libEGL.so.1":"rodin-libglvnd","libei.so.1":"libei","libeis.so.1":"libei","libfribidi.so.0":"fribidi",
    "libgbm.so.1":"mesa-kbase-provider","libgcr-4.so.4":"gcr-4","libgdk_pixbuf-2.0.so.0":"gdk-pixbuf2",
    "libgio-2.0.so.0":"glib2","libgirepository-2.0.so.0":"libgirepository","libgjs.so.0":"gjs",
    "libGLESv2.so.2":"rodin-libglvnd","libglib-2.0.so.0":"glib2","libGL.so.1":"rodin-libglvnd",
    "libgmodule-2.0.so.0":"glib2","libgnome-autoar-0.so.0":"gnome-autoar",
    "libgnome-desktop-4.so.2":"gnome-desktop-4","libgobject-2.0.so.0":"glib2",
    "libgraphene-1.0.so.0":"graphene","libgtk-4.so.1":"gtk4","libgudev-1.0.so.0":"libgudev",
    "libharfbuzz.so.0":"harfbuzz","libical-glib.so.4.0":"libical","libinput.so.10":"libinput",
    "libjson-glib-1.0.so.0":"json-glib","liblcms2.so.2":"lcms2","libm.so.6":"glibc",
    "libnm.so.0":"libnm","libpango-1.0.so.0":"pango","libpangocairo-1.0.so.0":"pango",
    "libpipewire-0.3.so.0":"libpipewire","libpixman-1.so.0":"pixman",
    "libpolkit-agent-1.so.0":"polkit","libpolkit-gobject-1.so.0":"polkit",
    "libpulse-mainloop-glib.so.0":"libpulse","libpulse.so.0":"libpulse","librsvg-2.so.2":"librsvg",
    "libsecret-1.so.0":"libsecret","libsoup-3.0.so.0":"libsoup3",
    "libstartup-notification-1.so.0":"startup-notification","libsystemd.so.0":"systemd-libs",
    "libudev.so.1":"systemd-libs","libwacom.so.9":"libwacom","libwayland-server.so.0":"wayland",
    "libX11.so.6":"libx11","libX11-xcb.so.1":"libx11","libXau.so.6":"libxau",
    "libxcb-res.so.0":"libxcb","libxcb.so.1":"libxcb","libXcomposite.so.1":"libxcomposite",
    "libXcursor.so.1":"libxcursor","libXext.so.6":"libxext","libXfixes.so.3":"libxfixes",
    "libXinerama.so.1":"libxinerama","libXi.so.6":"libxi","libxkbcommon.so.0":"libxkbcommon",
    "libxkbregistry.so.0":"libxkbcommon","libXrandr.so.2":"libxrandr",
}
LIMIT = 512 << 20


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def build_receipt(d, zip_path):
    # Run #52980658836 metadata was checked from GitHub: artifact ID
    # 18335423541, workflow_run.head_sha=RECIPE and digest=CI_ZIP_SHA.
    # BUILDINFO has a real empty recipe= in this run. Do not forge it.
    check(digest(zip_path)==CI_ZIP_SHA,"not the exact authenticated run #52980658836 ZIP")
    names={"BUILDINFO","NEEDED.txt","PACKAGES.txt","GNOME-Rodin-aarch64-alarm.tar.zst"}
    with zipfile.ZipFile(zip_path) as archive:
        check(set(archive.namelist())==names and len(archive.namelist())==len(names),
              "unexpected ZIP contents")
        for name in names:
            with archive.open(name) as stream:
                check(hashlib.file_digest(stream,"sha256").hexdigest()==digest(d/name),
                      f"artifact extracted file differs from official ZIP: {name}")
    lines=(d/"BUILDINFO").read_text().splitlines()
    check(sum(x.startswith("recipe=") for x in lines)==1 and
          ("recipe="+RECIPE in lines or "recipe=" in lines),
          "conflicting recipe in CI BUILDINFO")
    for name, sha in PINS.items():
        expected=f"{name} ref={sha} commit={sha} mode=pinned"
        check(lines.count(expected)==1 and sum(x.startswith(name+" ") for x in lines)==1,
              f"wrong pin/mode: {name}")
    check(sum(x.startswith("arch=aarch64 ") for x in lines)==1,"not ARM64 CI receipt")
    return lines


def pinned_file(path, url, sha, fetch):
    if not path.exists() and fetch:
        with urlopen(url,timeout=30) as stream, path.open("xb") as out:
            shutil.copyfileobj(stream,out)
    check(path.is_file() and digest(path)==sha, f"missing or wrong pinned donor: {path.name}")
    return path


def expand_zstd(p, tmp):
    out=tmp/(p.name+".tar")
    command=subprocess.Popen(["zstd","-dc","--",str(p)],stdout=subprocess.PIPE)
    total=0
    try:
        with out.open("xb") as stream:
            for chunk in iter(lambda:command.stdout.read(1<<20),b""):
                total+=len(chunk)
                check(total<=LIMIT,"oversized payload archive")
                stream.write(chunk)
        check(command.wait()==0,"zstd decompression failed")
    finally:
        if command.poll() is None:
            command.kill()
            command.wait()
    return out


def normalize(name):
    name=name.removeprefix("./")
    return name.rstrip("/")


def read_members(t, *, package=False):
    """Validate paths and links before extracting. No devices/hardlinks, symlink ancestors or setuid."""
    result={}
    for member in t:
        name=normalize(member.name)
        if name in ("",".") and member.isdir():
            continue
        if package and name in (".PKGINFO",".BUILDINFO",".MTREE"):
            check(member.isfile() and name not in result,"invalid metadata")
        else:
            parts=PurePosixPath(name).parts
            check(bool(parts) and parts[0]=="usr" and not any(x in ("",".","..") for x in parts)
                  and str(PurePosixPath(name))==name, f"non-usr or unsafe member: {name}")
            check(member.isfile() or member.isdir() or member.issym(), f"unsupported member: {name}")
            check(not member.mode&0o7000, f"special permissions: {name}")
            if member.issym():
                target=member.linkname
                resolved=posixpath.normpath(posixpath.join(posixpath.dirname(name),target))
                check(bool(target) and not target.startswith("/") and resolved.startswith("usr/"),
                      f"unsafe symlink: {name}")
        check(name not in result,f"duplicate member: {name}")
        result[name]=member
    for name in result:
        for parent in PurePosixPath(name).parents:
            p=str(parent)
            check(p not in result or result[p].isdir(),f"non-directory ancestor in archive: {p}")
    return result


def extract_checked(archive, dst):
    with tarfile.open(archive) as t:
        members=read_members(t)
        for name,m in sorted(members.items()):
            if m.isdir():
                (dst/name).mkdir(parents=True,exist_ok=True)
            elif m.isfile():
                target=dst/name
                target.parent.mkdir(parents=True,exist_ok=True)
                with t.extractfile(m) as data,target.open("xb") as out:
                    shutil.copyfileobj(data,out)
                target.chmod(m.mode&0o777)
        for name,m in members.items():
            if m.issym():
                target=dst/name
                target.parent.mkdir(parents=True,exist_ok=True)
                target.symlink_to(m.linkname)
    return {n for n,m in members.items() if not m.isdir()}


def pkginfo(t):
    info={}
    for line in t.extractfile(".PKGINFO").read().decode().splitlines():
        if " = " in line:
            key,val=line.split(" = ",1)
            info.setdefault(key,[]).append(val)
    return info


def stock_info(donors, runtime, fetch=False):
    depends=set()
    ownership={}
    for name,(filename,sha) in STOCK.items():
        path=pinned_file(donors/filename,
            "https://de3.mirror.archlinuxarm.org/aarch64/extra/"+filename,sha,fetch)
        with tarfile.open(path) as t:
            info=pkginfo(t)
            check(info.get("pkgname")==[name] and info.get("arch")==["aarch64"],f"wrong stock metadata {name}")
            upstream={m.name for m in t.getmembers() if m.name.startswith("usr/") and not m.isdir()}
        overlap=runtime&upstream
        missing=upstream-runtime
        if name in MANPAGES:
            check(not missing-MANPAGES[name],f"stock runtime files missing for {name}: {sorted(missing-MANPAGES[name])}")
            depends.update(info["depend"])
        else:
            check(not overlap,f"ownership collision with {name}: {sorted(overlap)}")
        ownership[name]={"sha256":sha,"version":info["pkgver"][0],"overlap":len(overlap),
                         "omitted_manpages":sorted(missing) if name in MANPAGES else []}
    depends-={"mutter","gnome-shell","libmutter-51.so=0-64","mesa","libglvnd"}
    depends.update(("rodin-libglvnd=1.7.1-1","mesa-kbase-provider=26.3.0-1"))
    return depends,ownership


def staged_profile_matches(profile_pkg,tmp,stage):
    check(digest(profile_pkg)==PROFILE_SHA,"wrong ALPM profile SHA (requires original #138 asset)")
    decoded=expand_zstd(profile_pkg,tmp)
    with tarfile.open(decoded) as t:
        members=read_members(t,package=True)
        files={n for n,m in members.items() if n.startswith("usr/") and not m.isdir()}
        check(files==PROFILE|{PROFILE_NOTICE},"unexpected ALPM profile paths")
        info=pkginfo(t)
        check(info.get("pkgname")==["gnome-rodin-profile"] and
              info.get("pkgver")==[VERSION+"-"+RELEASE] and
              "gnome-rodin-runtime="+VERSION+"-"+RELEASE in info.get("depend",[]),
              "profile package not paired")
        for name in PROFILE:
            member=members[name]
            check(member.isfile() and (stage/name).is_file() and not (stage/name).is_symlink(),
                  f"bad embedded profile file {name}")
            with t.extractfile(member) as stream:
                check(hashlib.file_digest(stream,"sha256").hexdigest()==digest(stage/name),
                      f"CI and original profile differ: {name}")


def exec_text(*argv):
    return subprocess.check_output(argv,text=True)


def resources(stage):
    lib=stage/"usr/lib/gnome-shell/libshell-51.so"
    def js(name):
        return subprocess.check_output(["gresource","extract",str(lib),"/org/gnome/shell/ui/"+name])
    for n in ("rodinProfile.js","rodinBatteryReadout.js"):
        check(js(n)==(REPO/"configs/gnome-rodin"/n).read_bytes(),f"wrong compiled resource {n}")
    for n,marker in {
        "appDisplay.js":b"removeItemById(id, persist = true)",
        "overviewControls.js":b"const mobileLogin",
        "panel.js":b"fromDisplayConfig",
        "status/volume.js":b"Audio input: mixer unavailable",
        "workspacesView.js":b"stripWidth",
    }.items():
        check(marker in js(n),f"missing integrated code in resource: {n}")
    check(b"icon.view.removeItemById(item.id, !rodin)" in js("appDisplay.js"),"folder dedup #129 absent")
    osk=stage/"usr/share/gnome-shell/gnome-shell-osk-layouts.gresource"
    for n in ("br-mobile.json","br-extended-mobile.json"):
        b=subprocess.check_output(["gresource","extract",str(osk),"/org/gnome/shell/osk-layouts/"+n])
        data=json.loads(b)
        chars=[k for lvl in data["levels"] for row in lvl["rows"] for item in row for k in item.get("strings",[])]
        check(data["locale"]=="pt_BR" and "ç" in chars and "Ç" in chars,f"Brazilian OSK absent: {n}")


def elf_audit(stage):
    needed=set()
    owned=set()
    count=0
    mutter=False
    for f in stage.rglob("*"):
        if not f.is_file() or f.is_symlink():
            continue
        with f.open("rb") as h:
            if h.read(4)!=b"\x7fELF":
                continue
        count+=1
        header=exec_text("readelf","-h",str(f))
        check(re.search(r"Machine:\s*AArch64\b",header) and re.search(r"Class:\s*ELF64\b",header),
              f"non-ARM64 ELF: {f.relative_to(stage)}")
        text=exec_text("readelf","-d",str(f))
        sonames=re.findall(r"\(SONAME\).*?\[(.*?)\]",text)
        owned.update(sonames)
        owned.add(f.name)
        needed.update(re.findall(r"\(NEEDED\).*?\[(.*?)\]",text))
        if f.relative_to(stage).as_posix()=="usr/lib/libmutter-51.so.0.0.0":
            mutter=sonames==["libmutter-51.so.0"]
        for runpath in re.findall(r"\((?:RUNPATH|RPATH)\).*?\[(.*?)\]",text):
            check(set(runpath.split(":"))<={"","/usr/lib/mutter-51","/usr/lib/gnome-shell","/usr/lib","$ORIGIN"},
                  f"non-target runpath in {f.relative_to(stage)}")
    check(mutter and count>3,"missing SONAME libmutter-51.so.0 or runtime ELF")
    unknown=(needed-owned)-NEEDED_PROVIDER.keys()
    check(not unknown,f"unreviewed external NEEDED: {sorted(unknown)}")
    return count,needed,{NEEDED_PROVIDER[n] for n in needed-owned}


def fingerprint(archive):
    p=REPO/"configs/gnome-rodin/acceptance/session-gate.py"
    spec=importlib.util.spec_from_file_location("gnome_gate",p)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    r=mod.fingerprint(archive)
    mod.validate_ref(r)
    return r


def make_manifest(stage):
    result={}
    for p in sorted(stage.rglob("*")):
        name=p.relative_to(stage).as_posix()
        if p.is_symlink():
            result[name]={"link":os.readlink(p)}
        elif p.is_file():
            result[name]={"sha256":digest(p),"mode":p.stat().st_mode&0o777}
    return result


def render_pkgbuild(sha,depends):
    def arr(values):
        check(all(re.fullmatch(r"[A-Za-z0-9_.+:-]+(?:[=<>]+[A-Za-z0-9_.+:-]+)?",v) for v in values),
              "unexpected dependency syntax")
        return " ".join("'"+v+"'" for v in sorted(values))
    return f'''# Generated from an audited, real #150 ARM64 build; no compilation.
pkgname=gnome-rodin-runtime
pkgver={VERSION}
pkgrel={RELEASE}
pkgdesc='GNOME Shell Mobile + Mutter Mobile Rodin, compiled CI payload'
arch=('aarch64')
url='https://github.com/Deivisan/rodin-mobile-shell'
license=('GPL-2.0-or-later' 'GPL-3.0-or-later')
depends=({arr(depends)})
# Name-only replacement for reviewed stock runtime files. SONAME measured.
# No fake versioned compatibility with arbitrary stock or automatic replacements.
provides=('gnome-shell' 'mutter' 'libmutter-51.so=0-64')
conflicts=('gnome-shell' 'mutter')
options=('!strip' '!debug' '!purge' '!zipman')
source=('runtime.tar.zst')
sha256sums=('{sha}')
package() {{
  cp -a --no-preserve=ownership "$srcdir/usr" "$pkgdir/"
}}
'''


def prepare(args):
    receipt=build_receipt(args.artifact,args.zip)
    archive=args.artifact/"GNOME-Rodin-aarch64-alarm.tar.zst"
    ref=fingerprint(archive)
    args.out.mkdir(parents=True,exist_ok=False)
    args.donors.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="gnome-rodin-runtime-",dir=args.out) as tmp:
        tmp=Path(tmp)
        stage=tmp/"stage"
        stage.mkdir()
        files=extract_checked(expand_zstd(archive,tmp),stage)
        check(PROFILE<=files,"combined CI artifact lacks the exact profile")
        staged_profile_matches(args.profile,tmp,stage)
        resources(stage)
        runtime=files-PROFILE
        dependencies,ownership=stock_info(args.donors,runtime,args.fetch_donors)
        count,needed,external=elf_audit(stage)
        declared=set((args.artifact/"NEEDED.txt").read_text().splitlines())
        check(declared==needed,"NEEDED receipt differs from actual ELF audit")
        dependencies.update(external-{"rodin-libglvnd","mesa-kbase-provider"})
        check(not {"mesa","libglvnd","llvm-libs","gnome-shell","mutter"} & dependencies,"stock/self dependency")
        # Move only exact listed profile files out of the private stage.
        for n in PROFILE:
            (stage/n).unlink()
        for name,sha in PINS.items():
            copying=pinned_file(args.donors/(name+"-COPYING"),
                f"https://gitlab.gnome.org/World/MobileShell/{name}/-/raw/{sha}/COPYING",COPYING_SHA,args.fetch_donors)
            target=stage/"usr/share/licenses/gnome-rodin-runtime"/(name+"-COPYING")
            target.parent.mkdir(parents=True,exist_ok=True)
            check(not target.exists(),"license path collision")
            shutil.copyfile(copying,target)
        for link in (f for f in stage.rglob("*") if f.is_symlink()):
            check(link.resolve(strict=True).is_relative_to(stage),f"missing or escaped runtime link: {link.name}")
        manifest=make_manifest(stage)
        # Reject an accidentally packaged stock graphics stack.
        forbidden=("usr/lib/libEGL.so","usr/lib/libGL.so","usr/lib/libGLESv2.so","usr/lib/libgbm.so","usr/lib/dri/","usr/lib/libLLVM")
        check(not any(n.startswith(forbidden) for n in manifest),"graphics provider collision in runtime")
        plain=tmp/"runtime.tar"
        with tarfile.open(plain,"w") as tar:
            for n in sorted(manifest):
                tar.add(stage/n,arcname=n,recursive=False,
                        filter=lambda m:normalize_tar_meta(m))
        payload=args.out/"runtime.tar.zst"
        subprocess.run(["zstd","-q","-f",str(plain),"-o",str(payload)],check=True)
        report={"recipe":RECIPE,"recipe_from":"GitHub workflow_run.head_sha + pinned artifact ZIP digest",
                "ci_run":CI_RUN,"artifact_id":CI_ARTIFACT,"ci_zip_sha256":CI_ZIP_SHA,
                "buildinfo_recipe_present":("recipe="+RECIPE in receipt),
                "upstream":PINS,"artifact_sha256":ref["artifact_sha256"],
                "buildinfo":receipt,"profile_sha256":PROFILE_SHA,"runtime_payload_sha256":digest(payload),
                "elf_count":count,"needed":sorted(needed),"dependencies":sorted(dependencies),
                "stock_ownership":ownership,"files":manifest,"physical":"NOT_TESTED",
                "closure":"PENDING_REAL_ALPM_DRY_RUN"}
        (args.out/"receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
        (args.out/"session-reference.json").write_text(json.dumps(ref,indent=2,sort_keys=True)+"\n")
        (args.out/"PKGBUILD").write_text(render_pkgbuild(digest(payload),dependencies))
    return report


def normalize_tar_meta(m):
    m.uid=m.gid=0
    m.uname=m.gname="root"
    m.mtime=1798704000
    return m


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--artifact",type=Path,required=True,help="directory downloaded from run #52980658836")
    p.add_argument("--zip",type=Path,required=True,help="original exact GitHub artifact ZIP")
    p.add_argument("--profile",type=Path,required=True,help="exact original profile ALPM")
    p.add_argument("--donors",type=Path,required=True,help="pinned stock metadata/license archives; no installed files copied")
    p.add_argument("--out",type=Path,required=True,help="new temporary build directory")
    p.add_argument("--fetch-donors",action="store_true")
    args=p.parse_args()
    try:
        report=prepare(args)
        print(json.dumps({k:v for k,v in report.items() if k!="files"},indent=2))
    except (OSError,ValueError,tarfile.TarError,subprocess.CalledProcessError) as e:
        print(f"RUNTIME BLOCKED: {e}",file=sys.stderr)
        return 3
    return 0


if __name__=="__main__":
    sys.exit(main())
