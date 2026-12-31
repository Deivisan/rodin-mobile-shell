"""Delegate only the transient test unit; never hand Android the host tree."""
import ctypes, os, subprocess
from pathlib import Path
def require(ok,why):
    if not ok:raise RuntimeError(why)
def isolate_cgroup(unit):
    path=Path("/proc/self/cgroup").read_text().strip()
    host_prefix="/system.slice/"+unit+".service"
    require(path=="0::"+host_prefix,"incorrect_service_group")
    require(os.stat("/proc/self/ns/mnt").st_ino!=os.stat("/proc/1/ns/mnt").st_ino,"need_private_mounts")
    old=os.stat("/proc/self/ns/cgroup").st_ino
    libc=ctypes.CDLL(None,use_errno=True)
    require(libc.unshare(0x02000000)==0,"unshare_cgroup")
    require(os.stat("/proc/self/ns/cgroup").st_ino!=old,"need_private_cgroup_namespace")
    require(Path("/proc/self/cgroup").read_text().strip()=="0::/","cgroup_namespace_not_root")
    subprocess.run(["mount","-t","cgroup2","-o","rw,nosuid,nodev,noexec","none","/sys/fs/cgroup"],check=True)
    try:
        fields=[r.split() for r in Path("/proc/self/mountinfo").read_text().splitlines() if r.split()[4]=="/sys/fs/cgroup"][-1]
        require(fields[3] in ("/",host_prefix),"cgroup_mount_root")
        pids={int(v) for v in Path("/sys/fs/cgroup/cgroup.procs").read_text().split()}
        require(pids=={os.getpid()},"unexpected_process_outside_delegation")
        probe=Path("/sys/fs/cgroup/wd-delegation-probe")
        probe.mkdir()
        probe.rmdir()
        print("cgroup_root=private_delegated_only; mkdir=PASS",flush=True)
    except BaseException:
        subprocess.run(["umount","/sys/fs/cgroup"],check=True)
        raise
