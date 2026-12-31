#!/usr/bin/env python3
"""Assemble only package-declared files; exclude host HOME, caches and state."""
from pathlib import Path, PurePosixPath
import fcntl,os,re,shutil,sys

def sections(p):
    d = {}
    k = None
    for s in p.read_text().splitlines():
        if s.startswith("%") and s.endswith("%"):
            k = s[1:-1]
            d.setdefault(k, [])
        elif k and s:
            d[k].append(s)
    return d

root, dest, manifest = (Path(s).resolve() for s in sys.argv[1:])
dest.mkdir(exist_ok=False)
db = root/"var/lib/pacman/local"
pkg = {}
provide = {}
for d in sorted(db.iterdir()):
    if not (d/"desc").is_file():
        continue
    info = sections(d/"desc")
    name, = info["NAME"]
    pkg[name] = d,info
    for p in info.get("PROVIDES", []):
        provide.setdefault(re.split(r'[<>!=]', p)[0], name)

allowed = ("usr/", "etc/fonts/", "etc/xdg/", "etc/dbus-1/", "etc/profile.d/")
ignored = ("usr/include/", "usr/lib/cmake/", "usr/share/man/", "usr/share/doc/", 
           "usr/share/gtk-doc/", "usr/lib/pkgconfig/", "usr/share/pkgconfig/")

queue = """filesystem bash coreutils grep sed gawk findutils util-linux procps-ng dbus
glib2 dconf gtk3 gtk4 libadwaita mesa libglvnd libfontconfig
phoc phosh stevia phosh-mobile-settings phosh-tour gnome-control-center gnome-desktop-common nautilus foot grim wtype wayland-utils
ttf-dejavu adwaita-icon-theme adwaita-icon-theme-legacy adwaita-cursors xdg-user-dirs gvfs pipewire
""".split()
queue = [x for x in queue if x != "libfontconfig"] # resolved through GTK's fontconfig
selected = set()
while queue:
    n = queue.pop()
    n = n if n in pkg else provide.get(n, n)
    if n in selected:
        continue
    if n not in pkg:
        sys.exit("Missing package dependency: "+n)
    _,i=pkg[n]
    selected.add(n)
    queue.extend(re.split(r"[<>!=]", s)[0] for s in i.get("DEPENDS", []))

for name in sorted(selected):
    d,i=pkg[name]
    for rel in sections(d/"files").get("FILES",[]):
        if rel.endswith("/") or not rel.startswith(allowed) or rel.startswith(ignored):
            continue
        p=PurePosixPath(rel)
        if p.is_absolute() or ".." in p.parts:
            raise ValueError(rel)
        if rel.endswith(".a") or rel.startswith("usr/share/locale/"):
            continue
        s,t=root/rel,dest/rel
        t.parent.mkdir(exist_ok=True,parents=True)
        if t.exists() or t.is_symlink():
            continue
        if s.is_symlink():
            t.symlink_to(os.readlink(s))
        elif s.is_file():
            try:
                with s.open("rb") as src,t.open("wb") as dst:
                    fcntl.ioctl(dst.fileno(), 0x40049409, src.fileno())
                shutil.copystat(s,t)
            except OSError:
                shutil.copy2(s,t)

for rel in ["etc","home","tmp","run","dev","proc","usr/lib","var"]:
    (dest/rel).mkdir(parents=True,exist_ok=True)
for a,b in {"bin":"usr/bin","sbin":"usr/bin","lib":"usr/lib","lib64":"usr/lib"}.items():
    p=dest/a
    if not p.is_symlink():
        p.symlink_to(b)
for rel,data in {
    "passwd":"root:x:0:0:root:/root:/usr/bin/bash\nlab:x:1000:1000:Rodin Lab:/home/lab:/usr/bin/bash\n",
    "group":"root:x:0:\nlab:x:1000:\n",
    "nsswitch.conf":"passwd: files\ngroup: files\nhosts: files\n",
    "hostname":"rodin-lab\n",
    "hosts":"127.0.0.1 localhost\n",
    "os-release": "NAME=\"Arch Linux ARM\"\nID=archarm\nPRETTY_NAME=\"Arch Linux ARM\"\n",
}.items():
    p=dest/"etc"/rel
    if p.is_symlink():
        p.unlink()
    p.write_text(data)
# Stable synthetic identity local to this sandbox, not the host's machine-id.
(dest/"etc/machine-id").write_text("4fc14dd201394b7080273908226c2f5c\n")
(dest/"var/lib/dbus").mkdir(exist_ok=True,parents=True)
(dest/"var/lib/dbus/machine-id").symlink_to("/etc/machine-id")
manifest.write_text("".join(f"{n} {pkg[n][1]['VERSION'][0]}\n" for n in sorted(selected)))
