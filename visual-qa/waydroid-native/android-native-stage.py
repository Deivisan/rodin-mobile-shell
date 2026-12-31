"""One bounded Waydroid userspace pilot, NOT a host Waydroid installer.

Input: private verified capsule path. Run with canonical hardware lease in a
transient delegated unit: private mount/network/ipc/tmp, quota, timeout. No
flash/reboot, host sysctl, driver, public network, ADB, playback or DSI.
"""
import fcntl, hashlib, json, os, platform, re, signal, struct, subprocess as sp, sys, tempfile, time
from pathlib import Path
def check(ok,why):
    if not ok: raise RuntimeError(why)
def run(*args,**kw): return sp.run([str(i) for i in args],check=True,**kw)
def prep():
    from gzip import open as gunzip
    check(platform.machine()=="aarch64" and platform.release().startswith("6.6.166-") and platform.release().endswith("-rodin-arch1"),"wrong_target")
    with gunzip("/proc/config.gz","rb") as f:
        check(hashlib.sha256(f.read()).hexdigest()=="722d5675421de350b16d76947d564610ba8ce9ffab4d98257cafc47b80456ef4","wrong_config")
    check(all(os.stat("/proc/self/ns/"+ns).st_ino!=os.stat("/proc/1/ns/"+ns).st_ino for ns in ("mnt","net","ipc")), "requires_isolation")
    links=json.loads(sp.check_output(["ip","-j","link"])); check(all(i["ifname"]=="lo" or (i["ifname"] in {"tunl0","gre0","gretap0","erspan0","ip_vti0","ip6_vti0","sit0","ip6tnl0","ip6gre0"} and "UP" not in i["flags"]) for i in links),"netns_link")
    check(all(not sp.check_output(["ip",v,"route","show","default"]).strip() for v in ("-4","-6")),"netns_default_route")
    z=[p.parent/"temp" for p in Path("/sys/class/thermal").glob("thermal_zone*/type") if p.read_text().strip()=="soc_max"]
    check(len(z)==1,"thermal_zone");return z[0],Path("/sys/class/power_supply/bms/temp")
def thermal(paths):
    t,b=[int(f.read_text()) for f in paths];check(1000<t<90000 and 100<b<390,"thermal_guard");return (t,b)
def empty_subids():
    # Private ephemeral range; exclude all allocated system accounts and
    # subordinate account assignments; no host UID/GID 0 in guest mappings.
    size=131072
    for base in (524288000,786432000):
        intervals=[]
        for fn in ("subuid","subgid","passwd","group"):
            f=Path("/etc")/fn
            if not f.is_file():continue
            for line in f.read_text().splitlines():
                row=line.split(":")
                if fn in ("subuid","subgid") and len(row)==3:
                    intervals.append((int(row[1]),int(row[1])+int(row[2])))
                elif len(row)>2 and row[2].isdigit(): intervals.append((int(row[2]),int(row[2])+1))
        if all(hi<=base or lo>=base+size for lo,hi in intervals):return base,size
    raise RuntimeError("no_free_lab_idmap")
def node_create(binders,idbase):
    control=binders/"binder-control"; out=[]
    with control.open("rb",buffering=0) as f:
        for n in ("binder","hwbinder","vndbinder"):
            d=bytearray(struct.pack("=256sII",("wd-"+n).encode(),0,0))
            fcntl.ioctl(f, (3<<30)|(len(d)<<16)|(ord("b")<<8)|1,d)
            _,major,minor=struct.unpack("=256sII",d)
            node=binders/("wd-"+n);os.chown(node,idbase,idbase);node.chmod(0o666)
            out.append((n,node,major,minor))
    return out
def main():
    temps=prep();initial=thermal(temps); max_t,max_b=initial
    capsule=Path(sys.argv[1])
    check(capsule.parent==Path("/root/rodin-mobile-lab/waydroid-private-a13") and re.fullmatch(r"[a-f0-9]{64}\.erofs",capsule.name),"scope")
    check(capsule.stem==sys.argv[2],"capsule_pin_not_expected")
    check(capsule.is_file() and not capsule.is_symlink() and len(capsule.stem)==64 and capsule.stat().st_uid==0 and capsule.stat().st_mode&0o222==0,"unverified_staging")
    base_id,nids=empty_subids()
    with tempfile.TemporaryDirectory(prefix="wd-android-") as t:
        b=Path(t);b.chmod(0o711)
        for n in ("capsule","raw","rawvendor","root","vendor","binders","androiddata","mp","agents/waydroid","xdg"): (b/n).mkdir(parents=True,mode=0o755)
        mounts=[]; child=None
        def mount(target,*a):
            run("mount",*a,target);mounts.append(target)
        try:
            mount(b/"capsule","-t","erofs","-o","loop,ro,nodev,nosuid",capsule)
            mount(b/"raw","-t","ext4","-o","loop,ro,noload,nodev,nosuid",b/"capsule/images/system.img")
            mount(b/"rawvendor","-t","ext4","-o","loop,ro,noload,nodev,nosuid",b/"capsule/images/vendor.img")
            # Host sees shifted owners but container root/Android system sees original IDs.
            for src,dst in (("raw","root"),("rawvendor","vendor")):
                mount(b/dst,"--bind","--map-users",f"0:{base_id}:{nids}","--map-groups",f"0:{base_id}:{nids}",b/src)
                check((b/dst).stat().st_uid==base_id,"idmap_mismatch")
            print("official_system_vendor=read_only_and_idmapped",flush=True)
            mount(b/"binders","-t","binder","-o","max=6,noexec,nosuid","binder")
            nodes=node_create(b/"binders",base_id)
            os.chown(b/"androiddata",base_id+1000,base_id+1000);(b/"androiddata").chmod(0o771)
            props=b/"waydroid.prop";props.write_text("sys.use_memfd=true\nro.adb.secure=1\nro.debuggable=0\nro.hardware.gralloc=default\nro.hardware.egl=swiftshader\ndebug.stagefright.ccodec=0\nro.vndk.lite=true\nwaydroid.stub_sensors_hal=1\nwaydroid.background_start=true\nwaydroid.xdg_runtime_dir=/run/xdg\nwaydroid.wayland_display=wayland-waydroid-native\nro.sf.lcd_density=240\n")
            props.chmod(0o444)
            # Separate guest cmdline and bootconfig files. Never chmod, leak or
            # falsify boot-state properties from the actual host.
            cmdline=b/"guest-cmdline";cmdline.write_text("\n");os.chown(cmdline,base_id,base_id);cmdline.chmod(0o440)
            bootcfg=b/"guest-bootconfig";bootcfg.write_text("\n");os.chown(bootcfg,base_id,base_id);bootcfg.chmod(0o440)
            deny="init_module finit_module delete_module _sysctl kexec_file_load kexec_load reboot"
            sec=b/"waydroid.seccomp";sec.write_text("2\nblacklist\n"+deny.replace(" ","\n")+"\nopen_by_handle_at errno 38\nadjtimex errno 0\nclock_adjtime errno 0\nclock_adjtime64 errno 0\nclock_settime errno 0\nclock_settime64 errno 0\nsettimeofday errno 0\nstime errno 0\nadd_key errno 0\nkeyctl errno 0\nrequest_key errno 0\nswapoff errno 0\nswapon errno 0\n")
            cfg=[ "lxc.uts.name = wd-native-android", "lxc.arch = aarch64",f"lxc.rootfs.path = dir:{b}/root",f"lxc.rootfs.mount = {b}/mp",f"lxc.idmap = u 0 {base_id} {nids}",f"lxc.idmap = g 0 {base_id} {nids}",
                  "lxc.net.0.type = empty","lxc.autodev = 0","lxc.console.path = none","lxc.tty.max = 0","lxc.pty.max = 4","lxc.no_new_privs = 1","lxc.cap.drop = sys_module sys_rawio sys_time sys_boot syslog audit_control mac_admin mac_override","lxc.cgroup2.devices.deny = a","lxc.mount.auto = proc:mixed cgroup:ro","lxc.init.cmd = /init",f"lxc.seccomp.profile = {sec}","lxc.seccomp.allow_nesting = 1"]
            def entry(src,dst,fs,opts):cfg.append(f"lxc.mount.entry = {src} {dst} {fs} {opts} 0 0")
            # No real Android B or host /data; this 'data' exists only in this
            # userspace test's private /tmp, and is removed after teardown.
            entry(b/"vendor","vendor","none","bind,ro")
            entry(props,"vendor/waydroid.prop","none","bind,ro")
            entry(b/"androiddata","data","none","bind")
            entry("tmpfs","dev","tmpfs","nosuid,mode=755,size=16M")
            for dst in ("run","tmp","var"):
                entry("tmpfs",dst,"tmpfs","nosuid,nodev,mode=755,size=16M")
            entry("sysfs","sys","sysfs","ro,nosuid,nodev,noexec")
            entry(cmdline,"proc/cmdline","none","bind")
            entry(bootcfg,"proc/bootconfig","none","bind,ro")
            # Initial-stage Android insists on creating these nodes itself.
            # Permit *creation only* for kernel-log major/minor: no read or write!
            # ProtectKernelLogs=yes is retained independently.
            cfg.append("lxc.cgroup2.devices.allow = c 1:11 m")
            for minor in (8,9):
                cfg.append(f"lxc.cgroup2.devices.allow = c 1:{minor} rwm")
            for n,path,maj,mino in nodes:
                entry(path,"dev/"+n,"none","bind,create=file")
                cfg.append(f"lxc.cgroup2.devices.allow = c {maj}:{mino} rw")
            for n in ("null","zero","full"):
                path=Path("/dev")/n;r=path.stat().st_rdev
                entry(path,"dev/"+n,"none","bind,create=file")
                cfg.append(f"lxc.cgroup2.devices.allow = c {os.major(r)}:{os.minor(r)} rw")
            file=b/"agents/waydroid/config";file.write_text("\n".join(cfg)+"\n")
            env=dict(os.environ,LD_LIBRARY_PATH=str(b/"capsule/lib"),XDG_RUNTIME_DIR=str(b/"xdg"))
            lc=str(b/"capsule/bin/lxc-start"); attach=str(b/"capsule/bin/lxc-attach"); args=["-P",str(b/"agents"),"-n","waydroid"]
            thermal(temps)
            trace=(len(sys.argv)>3 and sys.argv[3]=="trace-own-init")
            prefix=(["strace","-ff","-qq","-s","96","-e","trace=execve,execveat,exit_group,mount,umount2,mknod,mknodat,mkdir,mkdirat,chmod,fchmodat,openat,dup3,readlinkat,setuid,setgid,write","-o",str(b/"trace")] if trace else [])
            with (b/"stderr").open("wb") as err:
                child=sp.Popen([*prefix,lc,*args,"-F","-o",str(b/"log"),"-l","INFO"],env=env,stdin=sp.DEVNULL,stdout=err,stderr=err)
                services={};pid_seen=False
                for idx in range(38):
                    time.sleep(.1 if idx<10 else 2);tval,bval=thermal(temps);max_t=max(max_t,tval);max_b=max(max_b,bval)
                    if child.poll() is not None:break
                    info=sp.run([str(b/"capsule/bin/lxc-info"),*args,"-pH"],capture_output=True,text=True,env=env,timeout=3)
                    pid=info.stdout.strip()
                    if not pid.isdigit() or int(pid)<2:continue
                    # Verify correct namespaced identity before attaching.
                    proc=Path("/proc")/pid
                    if not (proc/"uid_map").exists():continue
                    mapping=(proc/"uid_map").read_text().split()
                    if mapping!=["0",str(base_id),str(nids)]:raise RuntimeError("unexpected_guest_mapping")
                    name=(proc/"comm").read_text().strip()
                    if name=="init":pid_seen=True
                    # Query fixed, non-personal properties only; no network.
                    for prop in ("init.svc.servicemanager","init.svc.hwservicemanager","init.svc.surfaceflinger","sys.boot_completed"):
                        try: rr=sp.run([attach,*args,"--","/system/bin/getprop",prop],env=env,stdout=sp.PIPE,stderr=sp.DEVNULL,timeout=3)
                        except sp.TimeoutExpired: continue
                        ans=rr.stdout.decode(errors="replace").strip()
                        if ans in ("1","running","stopped","restarting"):services[prop]=ans
                    if services.get("sys.boot_completed")=="1":break
                print("init_pid_seen="+str(pid_seen),"services="+json.dumps(services,sort_keys=True),f"peak_soc_mC={max_t} peak_bms_dC={max_b}",flush=True)
            if child.poll() is None:
                sp.run([str(b/"capsule/bin/lxc-stop"),*args,"-k"],env=env,timeout=7,capture_output=True)
                child.wait(timeout=3)
            if trace:
                # Only the /init exec in THIS process tree; do not report options,
                # environment, personal paths or payloads from other processes.
                for f in b.glob("trace.*"):
                    if f.stat().st_size>8*1024*1024: continue
                    lines=f.read_text(errors="replace").splitlines()
                    pos=next((i for i,l in enumerate(lines) if ('execve("/init"' in l or 'execveat(' in l and '"/init"' in l) and l.endswith('= 0')),None)
                    if pos is None:continue
                    print("traced_android_init_exec=PASS",flush=True)
                    for l in lines[pos+1:]:
                        if (" = -1 " in l or "= -1 " in l) and l.startswith(("mknod","mount(","mkdir","fchmod","chmod")):
                            print("init_refusal: "+l[:300],flush=True)
                    for l in lines[pos+1:][-28:]:
                        if l.startswith(("openat(","mount(","mknod","mkdir","exit_group","--- SIG","+++ killed","write(2,","write(1,")):
                            print("init_tail: "+l.replace(str(b),"<private>")[:350],flush=True)
            if not pid_seen or services.get("sys.boot_completed")!="1":
                errs=[]
                for path in (b/"log",b/"stderr"):
                    if path.is_file():errs.extend(q.replace(str(b),"<private>")[-280:] for q in path.read_text(errors="replace").splitlines() if (" ERROR " in q or "Failed" in q or "Started" in q or "exited" in q or "signal" in q) and "Continuing..." not in q)
                print("lxc_diagnostics="+json.dumps(list(dict.fromkeys(errs))[:7]),flush=True)
                raise RuntimeError("NO_ANDROID_BOOT_COMPLETED")
        finally:
            if child is not None and child.poll() is None:child.terminate();child.wait(timeout=5)
            for m in reversed(mounts):run("umount",m)
            print("private_mounts=unmounted",flush=True)
if __name__=="__main__":
    main()
