"""Zero-pressure native probe of delegated memory controller; no device exercise."""
import os, subprocess, platform, hashlib
from pathlib import Path
from cgroup_private import isolate_cgroup
from gzip import open as gunzip

def _setup():
    assert platform.machine()=="aarch64" and platform.release().endswith("-rodin-arch1")
    assert platform.release().startswith("6.6.166-")
    with gunzip("/proc/config.gz","rb") as f:
        assert hashlib.sha256(f.read()).hexdigest()=="722d5675421de350b16d76947d564610ba8ce9ffab4d98257cafc47b80456ef4"
    assert all(os.stat("/proc/self/ns/"+n).st_ino != os.stat("/proc/1/ns/"+n).st_ino for n in ("mnt","net","ipc"))
    assert Path("/proc/self/cgroup").read_text().strip()=="0::/system.slice/wd-rodin-private-memcg-canary.service"
    isolate_cgroup("wd-rodin-private-memcg-canary")

def main():
    _setup()
    root=Path("/sys/fs/cgroup")
    own=root/"wd-supervisor"; probe=root/"wd-empty-probe"
    moved=False; enabled=False
    try:
        assert "memory" in (root/"cgroup.controllers").read_text().split()
        assert not (root/"cgroup.subtree_control").read_text().strip()
        assert (root/"cgroup.procs").read_text().split()==[str(os.getpid())]
        own.mkdir();probe.mkdir()
        (own/"cgroup.procs").write_text(str(os.getpid()))
        moved=True
        assert Path("/proc/self/cgroup").read_text().strip()=="0::/wd-supervisor"
        assert not (root/"cgroup.procs").read_text().strip()
        # Enable memory only below the transient private service, never the
        # machine's root cgroup/system.slice or an existing application.
        (root/"cgroup.subtree_control").write_text("+memory")
        enabled=True
        assert "memory" in (root/"cgroup.subtree_control").read_text().split()
        (probe/"memory.max").write_text(str(64*1024*1024))
        (probe/"memory.high").write_text(str(48*1024*1024))
        assert not (probe/"cgroup.procs").read_text().strip()
        counts={}
        for line in (probe/"memory.events").read_text().splitlines():
            k,v=line.split()
            assert v.isdecimal()
            counts[k]=int(v)
        keys=("high","max","oom","oom_kill")
        assert all(k in counts and counts[k]==0 for k in keys)
        assert (probe/"memory.events").stat().st_mode & 0o004
        print("private_cgroup_type="+subprocess.check_output(["stat","-fc","%T",str(probe/"memory.events")],text=True).strip())
        print("delegated_memory_controller=true; root_processes=0; probe_processes=0")
        print("memory.high="+(probe/"memory.high").read_text().strip())
        print("memory.max="+(probe/"memory.max").read_text().strip())
        print("memory.current="+(probe/"memory.current").read_text().strip())
        print("memory.events="+",".join(k+":"+str(counts[k]) for k in keys))
        print("memory.pressure_present="+str((probe/"memory.pressure").exists()))
        print("pressure_generated=false")
    finally:
        if probe.exists():probe.rmdir()
        if enabled:(root/"cgroup.subtree_control").write_text("-memory")
        if moved:(root/"cgroup.procs").write_text(str(os.getpid()))
        if own.exists():own.rmdir()
        subprocess.run(["umount",str(root)],check=True)
        print("private_cgroups_removed_and_mount_unmounted=true")
if __name__=="__main__":
    main()
