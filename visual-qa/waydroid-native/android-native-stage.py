"""One bounded Waydroid userspace pilot, NOT a host Waydroid installer.

Input: private verified capsule path. Run with canonical hardware lease in a
transient delegated unit: private mount/network/ipc/tmp, quota, timeout. No
flash/reboot, host sysctl, driver, public network, ADB, playback or DSI.
"""
import base64, fcntl, hashlib, json, os, platform, re, signal, struct, subprocess as sp, sys, tempfile, time, threading, select
from pathlib import Path
from cgroup_private import isolate_cgroup
import local_lmkd_pilot as lm
UEVENTD_RC_PIN="85b38f6ba8ab92b866e0138dbd2c8f99ba8f3e935ee55155b610c10f983e8f2e"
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
# Read-only acceptance logic, shared with the desktop/launcher review. A
# single sys.boot_completed=1 can outlive a dead or restarting Android service.
CORE_SERVICES = ("lmkd", "zygote", "surfaceflinger")
STATUS_KEYS = {f"init.svc.{k}" for k in (
    *CORE_SERVICES, "servicemanager", "hwservicemanager", "apexd", "vold",
    "ueventd", "logd", "bpfloader", "boringssl_self_test64_vendor")}
PID_KEYS = {"init.svc_debug_pid."+k for k in CORE_SERVICES}
FLAG_KEYS = {"bpf.progs_loaded", "sys.boot_completed", "ro.cold_boot_done"}
ABI_KEYS = {"ro.product.cpu.abilist32", "ro.product.cpu.abilist64"}

def guest_snapshot(output):
    """Parse one successful getprop; absent/unreadable properties stay absent."""
    result, seen = {}, set()
    for line in output.decode(errors="replace").splitlines():
        m = re.fullmatch(r"\[([^]]+)\]: \[([^]]*)\]", line)
        if not m: continue
        key, val = m.groups()
        if key not in (STATUS_KEYS | PID_KEYS | FLAG_KEYS | ABI_KEYS): continue
        if key in seen: return {}  # ambiguous dump; do not blend values
        seen.add(key)
        if ((key in STATUS_KEYS and val in ("running", "stopping", "stopped", "restarting"))
            or (key in FLAG_KEYS and val in ("1", "0", "true", "false"))
            or (key in ABI_KEYS and val in ("", "arm64-v8a", "armeabi-v7a,armeabi"))
            or (key in PID_KEYS and re.fullmatch(r"[1-9][0-9]{0,6}", val) and int(val)>1)):
            result[key] = val
    return result

class GuestWindow:
    """Three or more coherent polls spanning >=5s. No cached fragments."""
    def __init__(self):
        self.reset()
    def reset(self):
        self.key, self.count, self.first, self.last = None, 0, 0., 0.
    def sample(self, t, guest, props):
        if (not guest or props.get("sys.boot_completed")!="1"
            or props.get("ro.product.cpu.abilist64")!="arm64-v8a"
            or props.get("ro.product.cpu.abilist32")!=""
            or any(props.get("init.svc."+n)!="running" for n in CORE_SERVICES)
            or any(not props.get("init.svc_debug_pid."+n) for n in CORE_SERVICES)):
            self.reset()
            return False
        key = (guest, *(props["init.svc_debug_pid."+n] for n in CORE_SERVICES))
        if len(set(key[1:])) != len(CORE_SERVICES):
            self.reset()
            return False
        if self.key != key or not 0 < t-self.last <= 4.0:
            self.key, self.count, self.first = key, 0, t
        self.last, self.count = t, self.count+1
        return self.count>=3 and t-self.first>=5.0

def main():
    temps=prep();initial=thermal(temps); max_t,max_b=initial
    capsule=Path(sys.argv[1])
    check(capsule.parent==Path("/root/rodin-mobile-lab/waydroid-private-a13") and re.fullmatch(r"[a-f0-9]{64}\.erofs",capsule.name),"scope")
    check(capsule.stem==sys.argv[2],"capsule_pin_not_expected")
    check(capsule.is_file() and not capsule.is_symlink() and len(capsule.stem)==64 and capsule.stat().st_uid==0 and capsule.stat().st_mode&0o222==0,"unverified_staging")
    experimental=len(sys.argv)==13 and sys.argv[9]=="local-memcg-lmkd"
    compat=len(sys.argv) in (6,7,8,9,13) and sys.argv[3]=="trace-own-init" and sys.argv[4]=="compat-private-dev"
    if len(sys.argv)>4:
        check(compat,"unknown_extra_args")
    shim=base64.b64decode(sys.argv[5],validate=True) if compat else None
    if compat:
        check(hashlib.sha256(shim).hexdigest()=="d5c6ececc85aeef7dfc3e0c5978f6912a055e39aa09c5cafe2f5c45d91e5d125","compat_pin")
    delegate=compat and len(sys.argv)>=7 and sys.argv[6]=="delegated-cgroup"
    if len(sys.argv)>=7:check(delegate,"unknown_cgroup_mode")
    uevent=delegate and len(sys.argv)>=8 and sys.argv[7]=="private-uevent-buffer"
    if len(sys.argv)>=8:check(uevent,"unknown_uevent_mode")
    no_bpf=uevent and len(sys.argv) in (9,13) and sys.argv[8]=="upstream-no-bpf"
    if len(sys.argv)>=9:check(no_bpf,"unknown_bpf_mode")
    if len(sys.argv)==13:check(experimental,"unknown_lmkd_mode")
    data=None
    if experimental:
        check(capsule.stem==lm.CAPSULE_SHA and capsule.stat().st_size==1030971392 and Path("/run/rodin-boot-tag").read_text().strip()==lm.COHORT,
              "candidate_requires_exact_capsule_and_boot_cohort")
        data=lm.candidate(capsule.parent,sys.argv[10])
        print("candidate_admitted=structural_elf_pin_only; abi_runtime=not_tested",flush=True)
    base_id,nids=empty_subids()
    with tempfile.TemporaryDirectory(prefix="wd-android-") as t:
        b=Path(t);b.chmod(0o711)
        for n in ("capsule","raw","rawvendor","root","vendor","binders","androiddata","mp","agents/waydroid","xdg"): (b/n).mkdir(parents=True,mode=0o755)
        mounts=[]; child=None; pipes=[]; reader=None; stop=threading.Event(); private_log=bytearray()
        def mount(target,*a):
            run("mount",*a,target);mounts.append(target)
        try:
            if delegate:
                isolate_cgroup("wd-rodin-private-a13-pilot")
                mounts.append(Path("/sys/fs/cgroup"))
            if experimental:
                root=Path("/sys/fs/cgroup")
                check("memory" in (root/"cgroup.controllers").read_text().split(),"memory_controller_not_delegated")
                high,maximum=lm.limits(sys.argv[11],sys.argv[12],
                    (root/"memory.high").read_text().strip(),(root/"memory.max").read_text().strip(),
                    (root/"memory.swap.max").read_text().strip())
                print("private_parent_controllers="+",".join((root/"cgroup.subtree_control").read_text().split())+
                    "; parent_process_count="+str(len((root/"cgroup.procs").read_text().split())),flush=True)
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
            import resource
            if no_bpf:
                check(resource.getrlimit(resource.RLIMIT_MEMLOCK)==(1073741824,1073741824),"private_memlock_limit")
                print("private_rlimit_memlock=1073741824; bpf_syscall_denied",flush=True)
            deny="init_module finit_module delete_module _sysctl kexec_file_load kexec_load reboot"
            sec=b/"waydroid.seccomp";sec.write_text("2\nblacklist\n"+deny.replace(" ","\n")+"\nopen_by_handle_at errno 38\nadjtimex errno 0\nclock_adjtime errno 0\nclock_adjtime64 errno 0\nclock_settime errno 0\nclock_settime64 errno 0\nsettimeofday errno 0\nstime errno 0\nadd_key errno 0\nkeyctl errno 0\nrequest_key errno 0\nswapoff errno 0\nswapon errno 0\n")
            if no_bpf:
                with sec.open("a") as f:f.write("bpf errno 1\n")
            cfg=[ "lxc.uts.name = wd-native-android", "lxc.arch = aarch64",f"lxc.rootfs.path = dir:{b}/root",f"lxc.rootfs.mount = {b}/mp",f"lxc.idmap = u 0 {base_id} {nids}",f"lxc.idmap = g 0 {base_id} {nids}",
                  "lxc.net.0.type = empty","lxc.autodev = 0","lxc.console.path = none","lxc.tty.max = 0","lxc.pty.max = 4","lxc.no_new_privs = 1","lxc.cap.drop = sys_module sys_rawio sys_time sys_boot syslog audit_control mac_admin mac_override","lxc.cgroup2.devices.deny = a",("lxc.mount.auto = proc:mixed cgroup:mixed:force" if delegate else "lxc.mount.auto = proc:mixed cgroup:ro"),"lxc.init.cmd = /init",f"lxc.seccomp.profile = {sec}","lxc.seccomp.allow_nesting = 1"]
            if no_bpf:
                cfg.append("lxc.cap.drop = bpf perfmon")
            if delegate:
                cfg+=["lxc.cgroup.relative = 1","lxc.namespace.clone = mnt pid uts ipc net user cgroup"]
            def entry(src,dst,fs,opts):cfg.append(f"lxc.mount.entry = {src} {dst} {fs} {opts} 0 0")
            if experimental:
                stock=b/"root/system/bin/lmkd"
                check(stock.is_file() and not stock.is_symlink() and lm.digest(stock.read_bytes())==lm.STOCK_SHA,
                      "stock_ota_lmkd_pin_mismatch")
                candidate=b/"lmkd.candidate"
                candidate.write_bytes(data);os.chown(candidate,base_id,base_id);candidate.chmod(0o555)
                cfg.extend(lm.config(high,maximum))
                # Required read-only override of one existing guest path. No
                # global bind, no stock fallback, no write to the OTA.
                entry(candidate,"system/bin/lmkd","none","bind,ro")
                print("guest_lmkd_override_sha="+sys.argv[10],flush=True)
            # No real Android B or host /data; this 'data' exists only in this
            # userspace test's private /tmp, and is removed after teardown.
            entry(b/"vendor","vendor","none","bind,ro")
            if uevent:
                orig=(b/"root/system/etc/ueventd.rc").read_bytes()
                check(hashlib.sha256(orig).hexdigest()==UEVENTD_RC_PIN,"unexpected_uevent_config")
                # Lower this guest's requested buffer, not host net.core.rmem_max.
                # A user namespace intentionally never receives host hotplug
                # broadcasts. The real critical ueventd process remains enabled.
                check(orig.count(b"uevent_socket_rcvbuf_size 16M")==1,"unexpected_buffer")
                private_rc=b/"ueventd.private.rc"
                private_rc.write_bytes(orig.replace(b"uevent_socket_rcvbuf_size 16M",b"uevent_socket_rcvbuf_size 128K"))
                private_rc.chmod(0o444)
                entry(private_rc,"system/etc/ueventd.rc","none","bind,ro")
                print("ueventd_guest_buffer=128KiB",flush=True)
            entry(props,"vendor/waydroid.prop","none","bind,ro")
            entry(b/"androiddata","data","none","bind")
            entry("tmpfs","dev","tmpfs","nosuid,mode=755,size=16M")
            for dst in ("run","tmp","var"):
                entry("tmpfs",dst,"tmpfs","nosuid,nodev,mode=755,size=16M")
            entry("sysfs","sys","sysfs","ro,nosuid,nodev,noexec")
            entry(cmdline,"proc/cmdline","none","bind")
            entry(bootcfg,"proc/bootconfig","none","bind" if compat else "bind,ro")
            # Initial-stage Android insists on creating these nodes itself.
            # Permit *creation only* for kernel-log major/minor: no read or write!
            # ProtectKernelLogs=yes is retained independently.
            if not compat:
                cfg.append("lxc.cgroup2.devices.allow = c 1:11 m")
                for minor in (8,9):cfg.append(f"lxc.cgroup2.devices.allow = c 1:{minor} rwm")
            else:
                lib=b/"librodin_init_dev.so";lib.write_bytes(shim);lib.chmod(0o444)
                entry(lib,"run/librodin_init_dev.so","none","bind,ro,create=file")
                cfg.append("lxc.environment = LD_PRELOAD=/run/librodin_init_dev.so")
                for name in ("kmsg","kmsg_debug"):
                    path=b/(name+".fifo");os.mkfifo(path,0o600);os.chown(path,base_id,base_id)
                    pipes.append(os.open(path,os.O_RDWR|os.O_NONBLOCK|os.O_CLOEXEC))
                    entry(path,"dev/"+name,"none","bind,create=file")
                def drain():
                    while not stop.is_set():
                        for fd in select.select(pipes,[],[],.08)[0]:
                            try: data=os.read(fd,8192)
                            except BlockingIOError: continue
                            if data:
                                private_log.extend(data)
                                if len(private_log)>128*1024:del private_log[:len(private_log)-128*1024]
                reader=threading.Thread(target=drain,daemon=True);reader.start()
                print("compat_adapter=sha_verified_fifo_only_no_host_log",flush=True)
            for n,path,maj,mino in nodes:
                entry(path,"dev/"+n,"none","bind,create=file")
                cfg.append(f"lxc.cgroup2.devices.allow = c {maj}:{mino} rw")
            for n in (("null","zero","full","random","urandom") if compat else ("null","zero","full")):
                path=Path("/dev")/n;r=path.stat().st_rdev
                entry(path,"dev/"+n,"none","bind,create=file")
                cfg.append(f"lxc.cgroup2.devices.allow = c {os.major(r)}:{os.minor(r)} rw")
            file=b/"agents/waydroid/config";file.write_text("\n".join(cfg)+"\n")
            env=dict(os.environ,LD_LIBRARY_PATH=str(b/"capsule/lib"),XDG_RUNTIME_DIR=str(b/"xdg"))
            lc=str(b/"capsule/bin/lxc-start"); attach=str(b/"capsule/bin/lxc-attach"); args=["-P",str(b/"agents"),"-n","waydroid"]
            thermal(temps)
            trace=(len(sys.argv)>3 and sys.argv[3]=="trace-own-init")
            prefix=(["strace","-ff","-qq","-s","96","-e","trace=execve,execveat,bpf,setrlimit,prlimit64,setpriority,sched_setscheduler,epoll_ctl,faccessat,faccessat2,listen,statx,socket,setsockopt,getsockopt,bind,exit_group,mount,umount2,mknod,mknodat,mkdir,mkdirat,chmod,fchmodat,openat,setns,unshare,capset,prctl,dup3,readlinkat,setuid,setgid,write","-o",str(b/"trace")] if trace else [])
            with (b/"stderr").open("wb") as err:
                child=sp.Popen([*prefix,lc,*args,"-F","-o",str(b/"log"),"-l","INFO"],env=env,stdin=sp.DEVNULL,stdout=err,stderr=err)
                services={};pid_seen=False;guest_logs=[]; stable=False; window=GuestWindow(); budget_seen=False
                for idx in range(38):
                    time.sleep(.1 if idx<10 else 2);tval,bval=thermal(temps);max_t=max(max_t,tval);max_b=max(max_b,bval)
                    if child.poll() is not None:break
                    info=sp.run([str(b/"capsule/bin/lxc-info"),*args,"-pH"],capture_output=True,text=True,env=env,timeout=3)
                    pid=info.stdout.strip()
                    if info.returncode or not pid.isdigit() or int(pid)<2:
                        window.reset(); services={}; continue
                    # Verify correct namespaced identity before attaching.
                    proc=Path("/proc")/pid
                    if not (proc/"uid_map").exists():
                        window.reset(); services={}; continue
                    mapping=(proc/"uid_map").read_text().split()
                    if mapping!=["0",str(base_id),str(nids)]:raise RuntimeError("unexpected_guest_mapping")
                    if delegate:
                        check(os.stat(proc/"ns/cgroup").st_ino!=os.stat("/proc/self/ns/cgroup").st_ino,"guest_does_not_have_cgroup_namespace")
                        if experimental:
                            check(os.stat(proc/"ns/mnt").st_ino!=os.stat("/proc/self/ns/mnt").st_ino,"guest_mount_namespace_missing")
                    name=(proc/"comm").read_text().strip()
                    if name!="init":
                        window.reset(); services={}; continue
                    pid_seen=True
                    # stat field 22 (after the final parenthesised comm) identifies
                    # this instance of init even if Linux recycles its host PID.
                    try:
                        start=(proc/"stat").read_text().rsplit(")",1)[1].split()[19]
                        rr=sp.run([attach,*args,"--","/system/bin/getprop"],env=env,stdout=sp.PIPE,stderr=sp.DEVNULL,timeout=3)
                        same=(proc/"stat").read_text().rsplit(")",1)[1].split()[19]==start
                    except (FileNotFoundError, ProcessLookupError, sp.TimeoutExpired, IndexError):
                        window.reset(); services={}; continue
                    services=guest_snapshot(rr.stdout) if same and not rr.returncode else {}
                    if experimental:
                        # Inspect only this already verified guest's namespace.
                        # Keep failures in the normal log/stop/unmount path.
                        try:
                            budget=sp.run([attach,*args,"--","/system/bin/sh","-c",
                                "cat /proc/self/cgroup && grep ' /sys/fs/cgroup ' /proc/self/mountinfo && "
                                "cat /sys/fs/cgroup/memory.high /sys/fs/cgroup/memory.max "
                                "/sys/fs/cgroup/memory.swap.max /sys/fs/cgroup/memory.events.local"],
                                env=env,capture_output=True,timeout=3)
                            check(budget.returncode==0,"guest_budget_unavailable")
                            counts=lm.guest_budget(budget.stdout,high,maximum)
                            if not budget_seen:
                                print("guest_local_budget="+json.dumps(dict(high=high,max=maximum,events=counts)),flush=True)
                                budget_seen=True
                            lp=services.get("init.svc_debug_pid.lmkd")
                            if lp and services.get("init.svc.lmkd")=="running":
                                verified=sp.run([attach,*args,"--","/system/bin/toybox","sha256sum","/proc/"+lp+"/exe"],
                                                env=env,capture_output=True,timeout=3)
                                # A restarting process can disappear between the
                                # coherent property sample and opening its exe.
                                # Such a sample cannot count or authorize a pass.
                                if verified.returncode or not verified.stdout.split():
                                    window.reset()
                                    continue
                                check(verified.stdout.split()[:1]==[sys.argv[10].encode()],
                                      "running_guest_lmkd_not_candidate")
                            else:
                                window.reset()
                                continue
                        except (OSError,ValueError,RuntimeError,sp.SubprocessError) as exc:
                            print("guest_lmkd_candidate_blocked="+type(exc).__name__+":"+str(exc)[:160],flush=True)
                            window.reset()
                            stable=False
                            break
                    stable=window.sample(time.monotonic(),(pid,start),services)
                    if services.get("init.svc.logd")=="running" and idx%3==0:
                        try:
                            r=sp.run([attach,*args,"--","/system/bin/logcat","-d","-t","50","-s","lmkd","lowmemorykiller","Zygote","SurfaceFlinger"],env=env,stdout=sp.PIPE,stderr=sp.DEVNULL,timeout=2)
                            # Only named Android guest log tags; no host logs.
                            for msg in r.stdout.decode(errors="replace").splitlines():
                                if re.search(r"(?i) (lmkd|lowmemorykiller|Zygote|SurfaceFlinger)\s*:",msg):
                                    guest_logs.append(msg[:320])
                                    if len(guest_logs)>120:guest_logs=guest_logs[-120:]
                        except sp.TimeoutExpired:pass
                    if stable:break
                if guest_logs: print("guest_late_services_log="+json.dumps(list(dict.fromkeys(guest_logs))[-50:]),flush=True)
                print("init_pid_seen="+str(pid_seen),"services="+json.dumps(services,sort_keys=True),f"peak_soc_mC={max_t} peak_bms_dC={max_b}",flush=True)
            if child.poll() is None:
                sp.run([str(b/"capsule/bin/lxc-stop"),*args,"-k"],env=env,timeout=7,capture_output=True)
                child.wait(timeout=3)
            if compat:
                time.sleep(.2)
                stop.set();reader.join(timeout=.3)
                lines=private_log.decode(errors="replace").splitlines()
                safe=[l[:300] for l in lines if re.search(r"(?i)init: (init |.+ failed|.+denied|.+fatal|.+abort|.+starting service|.+second stage)",l)]
                print("private_android_init_log="+json.dumps(safe[:15]+safe[-25:]),flush=True)
                critical=[l[:500] for l in lines if re.search(r"(?i)^<[0123]>|abort|fatal|exception|terminat|uncaught|cannot link|self-test|reboot_on_failure|shutting down|vold:|linkerconfig:",l)]
                print("private_android_critical_log="+json.dumps(critical[-95:]),flush=True)
            if trace:
                # Only the /init exec in THIS process tree; do not report options,
                # environment, personal paths or payloads from other processes.
                for f in b.glob("trace.*"):
                    if f.stat().st_size>8*1024*1024: continue
                    lines=f.read_text(errors="replace").splitlines()
                    pos=next((i for i,l in enumerate(lines) if ('execve("/init"' in l or 'execveat(' in l and '"/init"' in l) and l.endswith('= 0')),None)
                    if pos is None:
                        if compat:
                            target=next((v for v in ("/system/bin/bootstrap/linkerconfig","/system/bin/linkerconfig","/system/bin/apexd","/system/bin/vold","/system/bin/lmkd","/system/bin/app_process64","/system/bin/surfaceflinger","/system/bin/bpfloader","/system/bin/ueventd","/vendor/bin/boringssl_self_test64","/vendor/bin/boringssl_self_test32") if any(row.startswith("execve(") and row[8:].startswith(v+'"') for row in lines)),None)
                            if target:
                                ex=next((l for l in lines if l.startswith("execve(") and l[8:].startswith(target+'"')),"")
                                status=ex.rsplit(" = ",1)[-1][:80]
                                errs=[]
                                for row in lines:
                                    if target=="/system/bin/ueventd" and row.startswith(("socket(","setsockopt(","getsockopt(","bind(")) and ("NETLINK_KOBJECT_UEVENT" in row or "SO_RCVBUF" in row or "SO_RCVBUFFORCE" in row or "AF_NETLINK" in row):
                                        print("uevent_socket_proof="+row[:240],flush=True)
                                    if target=="/system/bin/bpfloader" and row.startswith(("bpf(","setrlimit(","prlimit64(")):
                                        if row.startswith("bpf("):
                                            operation=row.split("(",1)[1].split(",",1)[0].strip()
                                            result=row.rsplit(" = ",1)[-1][:110] if " = " in row else "not_retained"
                                            print("bpfloader_guest_trace="+operation+" => "+result,flush=True)
                                        else:print("bpfloader_guest_trace="+row[:240],flush=True)
                                    if target in ("/system/bin/lmkd","/system/bin/app_process64","/system/bin/surfaceflinger"):
                                        if ((row.startswith(("openat(","faccessat(","faccessat2(")) and any(k in row for k in ("/proc/pressure","/sys/fs/cgroup","memory.pressure","memory.events","memory.pressure_level","/dev/memcg","/dev/socket","/linkerconfig/")))
                                            or (row.startswith(("setpriority(","setrlimit(","prlimit64(","sched_setscheduler(","epoll_ctl(","listen(")) and " = -1 " in row)
                                            or (row.startswith("write(") and ("some " in row or "full " in row)) or row.startswith("exit_group(")):
                                            print("late_service_probe="+target+":"+row[:400],flush=True)
                                    if row.startswith("exit_group("):
                                        errs.append(row[:120])
                                    if row.startswith(("openat(","mount(","mkdir","statx(")) and (" EACCES " in row or " EPERM " in row or (" ENOENT " in row and ("/apex/" in row or ".so" in row or "ld.config.txt" in row))):
                                        errs.append(row.replace(str(b),"<private>")[:180])
                                print("child_probe="+json.dumps(dict(executable=target,exec_status=status,tail=errs[-5:])),flush=True)
                        continue
                    print("traced_android_init_exec=PASS",flush=True)
                    if compat:
                        seen=any('/run/librodin_init_dev.so"' in row and '= -1 ' not in row for row in lines[pos+1:])
                        stage2=any('execve("/system/bin/init"' in row and 'second_stage' in row and '= 0' in row for row in lines[pos+1:])
                        checked=any('statx(AT_FDCWD, "/dev/kmsg"' in row and '= 0' in row for row in lines[pos+1:])
                        print("adapter_linker_open="+str(seen),"adapter_validated_kmsg="+str(checked),"init_second_stage_exec="+str(stage2),flush=True)
                    for l in lines[pos+1:]:
                        if (" = -1 " in l or "= -1 " in l) and l.startswith(("mknod","mount(","mkdir","fchmod","chmod","setns","unshare","capset")):
                            print("init_refusal: "+l[:300],flush=True)
                    for l in lines[pos+1:][-28:]:
                        if l.startswith(("openat(","mount(","mknod","mkdir","setns","prctl","exit_group","--- SIG","+++ killed","write(2,","write(1,")):
                            print("init_tail: "+l.replace(str(b),"<private>")[:350],flush=True)
            if not pid_seen or not stable:
                errs=[]
                for path in (b/"log",b/"stderr"):
                    if path.is_file():errs.extend(q.replace(str(b),"<private>")[-280:] for q in path.read_text(errors="replace").splitlines() if (" ERROR " in q or "Failed" in q or "Started" in q or "exited" in q or "signal" in q) and "Continuing..." not in q)
                print("lxc_diagnostics="+json.dumps(list(dict.fromkeys(errs))[:7]),flush=True)
                raise RuntimeError("NO_STABLE_ANDROID_CORE_SERVICES")
            print("android_core=stable_sampled; application_window=not_tested; graphics_backend=not_tested",flush=True)
        finally:
            stop.set()
            if reader is not None:reader.join(timeout=.4)
            for fd in pipes:os.close(fd)
            if child is not None and child.poll() is None:
                if experimental:
                    # Stop only the freshly created instance from its private
                    # LXC path. Never stop the system's real Waydroid service.
                    try: sp.run([str(b/"capsule/bin/lxc-stop"),*args,"-k"],env=env,timeout=7,capture_output=True)
                    except sp.SubprocessError: pass
                    try: child.wait(timeout=3)
                    except sp.TimeoutExpired: pass
                if child.poll() is None:
                    child.terminate();child.wait(timeout=5)
            for m in reversed(mounts):run("umount",m)
            print("private_mounts=unmounted",flush=True)
if __name__=="__main__":
    main()
