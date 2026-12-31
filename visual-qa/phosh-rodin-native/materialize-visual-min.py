#!/usr/bin/env python3
"""Minimal Phosh visual fixture; static ELF + explicit runtime data closure."""
from pathlib import Path
import fcntl,os,re,shutil,subprocess,sys
src,dst=map(Path,sys.argv[1:])
src=src.resolve();dst=dst.resolve()
dst.mkdir(exist_ok=False)
seen=set()
def copy(p):
    rel=p.relative_to(src)
    q=dst/rel
    if q.exists() or q.is_symlink():return
    q.parent.mkdir(parents=True,exist_ok=True)
    if p.is_symlink():
        link=os.readlink(p)
        q.symlink_to(link)
        target=(src/link.lstrip('/')) if link.startswith('/') else (p.parent/link).resolve()
        # Only source files and directories; never host symlink targets.
        if target.is_relative_to(src) and target.exists():
            if target.is_dir(): tree(target)
            else: copy(target)
    elif p.is_file():
        try:
            with p.open("rb") as a,q.open("wb") as b: fcntl.ioctl(b,0x40049409,a.fileno())
            shutil.copystat(p,q)
        except OSError:
            shutil.copy2(p,q)
    elif p.is_dir():
        q.mkdir(exist_ok=True)
def tree(p):
    for root,dirs,files in os.walk(p,followlinks=False):
        base=Path(root)
        for s in sorted(dirs+files):
            copy(base/s)
def elf(path):
    copy(path)
    p=path.resolve()
    if p in seen or not p.is_relative_to(src) or not p.is_file():return
    seen.add(p)
    with p.open('rb') as f:
        if f.read(4)!=b'\x7fELF':return
    s=subprocess.run(['readelf','-d',str(p)],check=True,capture_output=True,text=True).stdout
    own=p.parent
    search=[own,src/'usr/lib',src/'usr/lib/pulseaudio',src/'usr/lib/samba']
    for vec in re.findall(r'Library (?:runpath|rpath): \[(.*?)\]',s):
        for part in vec.split(':'):
            if part.startswith('$ORIGIN'):
                search.append(own/part.removeprefix('$ORIGIN').lstrip('/'))
            elif part.startswith('/'):
                search.append(src/part.lstrip('/'))
    for lib in re.findall(r'Shared library: \[(.*?)\]',s):
        for folder in search:
            f=folder/lib
            if f.is_file():
                elf(f);break
        else:
            raise FileNotFoundError(f'{p}: {lib}')
for a,b in {"bin":"usr/bin","sbin":"usr/bin","lib":"usr/lib","lib64":"usr/lib"}.items():
    (dst/a).symlink_to(b)
for rel in ('home/lab','tmp','run','dev','proc','var/lib/dbus','phosh-bench','phosh-results','phosh-runtime'):
    (dst/rel).mkdir(parents=True,exist_ok=True)
tree(src/'etc')
(dst/'var/lib/dbus/machine-id').symlink_to('/etc/machine-id')
for name in """
bash sh gdbus dbus-daemon dbus-update-activation-environment gsettings dconf
cat find grep ls mkdir sleep uname sort
phoc phosh-mobile-settings phosh-osk-stevia nautilus foot grim wayland-info wtype
bwrap xdg-user-dirs-update
""".split():
    elf(src/'usr/bin'/name)
for name in 'usr/lib/ld-linux-aarch64.so.1 usr/lib/phosh/phosh usr/lib/gvfsd usr/lib/gvfsd-metadata usr/lib/dconf-service'.split():
    if (src/name).exists():elf(src/name)
for rel in """
usr/lib/gtk-3.0 usr/lib/gtk-4.0 usr/lib/gio/modules usr/lib/glycin-loaders usr/lib/tinysparql-3.0
usr/lib/glycin-gtk4 usr/lib/gdk-pixbuf-2.0 usr/lib/gconv usr/lib/phosh/plugins
usr/lib/locale usr/share/glib-2.0/schemas usr/share/dbus-1 usr/share/gtk-3.0
usr/share/gtk-4.0 usr/share/themes usr/share/icons usr/share/mime
usr/share/X11/xkb usr/share/xkeyboard-config-2 usr/share/terminfo
usr/share/phosh usr/share/phosh-osk-stevia usr/share/phosh-mobile-settings
usr/share/nautilus usr/share/foot usr/share/glycin-loaders usr/share/language-subtag-registry
""".split():
    p=src/rel
    if p.exists() or p.is_symlink():
        if p.is_symlink():copy(p)
        else:tree(p)
        for f in sorted(p.rglob('*')):
            if f.is_file() and (f.suffix=='.so' or os.access(f,os.X_OK)):
                elf(f)
for filename in ("gst-plugin-scanner","libgstplayback.so","libgstcoreelements.so","libgsttypefindfunctions.so","libgstapp.so","libgstaudioconvert.so","libgstaudioresample.so","libgstvideoconvertscale.so","libgstautodetect.so"):
    elf(src/"usr/lib/gstreamer-1.0"/filename)
for rel in ['usr/share/fonts/TTF','usr/share/fonts/noto']:
    for f in sorted((src/rel).glob('*.ttf')):
        if re.search(r'DejaVu|^NotoSans(-|Mono-)',f.name):
            copy(f)
for base in ['org.gnome.Nautilus','foot','mobi.phosh.Phoc','mobi.phosh.Shell',
             'mobi.phosh.MobileSettings','sm.puri.OSK0']:
    copy(src/'usr/share/applications'/f'{base}.desktop')
subprocess.run(["update-mime-database",str(dst/"usr/share/mime")],check=True)
print("Input ELF objects traversed:",len(seen))
