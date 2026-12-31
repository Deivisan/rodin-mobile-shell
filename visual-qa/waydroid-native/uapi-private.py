"""Rodin/.166 isolated binder and anonymous-memory canary; no real host nodes."""
from pathlib import Path
import json, fcntl, hashlib, mmap, os, platform, struct, subprocess, tempfile

def require(ok, message):
    if not ok:
        raise SystemExit("BLOCKED: "+message)

def guard():
    require(platform.machine()=="aarch64" and platform.release().startswith("6.6.166-") and platform.release().endswith("-rodin-arch1"),"Rodin .166 required")
    from gzip import open as gunzip
    with gunzip("/proc/config.gz","rb") as source:
        require(hashlib.sha256(source.read()).hexdigest()=="722d5675421de350b16d76947d564610ba8ce9ffab4d98257cafc47b80456ef4","wrong kernel config")
    require(all(os.stat("/proc/self/ns/"+n).st_ino != os.stat("/proc/1/ns/"+n).st_ino for n in ("mnt","net","ipc")), "requires distinct mount/network/ipc namespaces")
    # Android GKI registers default down tunnel stubs inside *every* new netns.
    # Distinct namespace, no non-loopback link UP, no physical interface,
    # no IPv4/IPv6 default route. Do not change the host network.
    links=json.loads(subprocess.check_output(["ip","-j","link"]))
    tunnels={"tunl0","gre0","gretap0","erspan0","ip_vti0","ip6_vti0","sit0","ip6tnl0","ip6gre0"}
    require(any(i["ifname"]=="lo" for i in links) and all(i["ifname"]=="lo" or (i["ifname"] in tunnels and "UP" not in i["flags"]) for i in links), "netns has unexpected or active network interface")
    require(all(not subprocess.check_output(["ip",af,"route","show","default"]).strip() for af in ("-4","-6")), "default route in test netns")
    require("rw" in subprocess.check_output(["findmnt","-n","-T","/tmp","-o","OPTIONS"],text=True).split(","),"no writable private scratch")
    power=Path("/sys/class/power_supply/bms/temp")
    soc=[p.parent/"temp" for p in Path("/sys/class/thermal").glob("thermal_zone*/type") if p.read_text().strip()=="soc_max"]
    require(len(soc)==1 and 1000<int(soc[0].read_text())<90000 and 100<int(power.read_text())<390, "thermal sample missing/over cap")

def ioctlrw(n, size):
    return (3<<30)|(size<<16)|(ord("b")<<8)|n

def main():
    guard()
    with tempfile.TemporaryDirectory(prefix="waydroid-binder-") as scratch:
        subprocess.run(["mount","-t","binder","-o","max=6,nosuid,noexec","binder",scratch],check=True)
        try:
            names=("wd-binder","wd-hwbinder","wd-vndbinder")
            with open(Path(scratch)/"binder-control","rb",buffering=0) as ctl:
                for name in names:
                    entry=bytearray(struct.pack("=256sII",name.encode(),0,0))
                    fcntl.ioctl(ctl,ioctlrw(1,len(entry)),entry)
                    with open(Path(scratch)/name,"r+b",buffering=0) as node:
                        version=bytearray(4)
                        fcntl.ioctl(node,ioctlrw(9,len(version)),version)
                        require(struct.unpack("=i",version)[0]==8, "Binder ABI unexpected")
                    print(name+"=protocol8")
            with os.fdopen(os.memfd_create("rodin-wd",os.MFD_ALLOW_SEALING|os.MFD_CLOEXEC),"w+b",buffering=0) as fd:
                fd.write(b"rodin")
                fcntl.fcntl(fd,fcntl.F_ADD_SEALS,fcntl.F_SEAL_GROW|fcntl.F_SEAL_SHRINK|fcntl.F_SEAL_WRITE)
                with mmap.mmap(fd.fileno(),0,access=mmap.ACCESS_READ) as mm:
                    require(mm[:]==b"rodin","memfd map")
            print("memfd=write-seal-map")
        finally:
            subprocess.run(["umount",scratch],check=True)
    print("private_binderfs=unmounted")
if __name__=="__main__":
    main()
