"""Admission and receipts for the explicit private Android-13 LMKD candidate.

Never changes the host's cgroup thresholds or mounts. The caller requests
the existing LXC payload to have narrower per-container limits.
"""
import hashlib,json,os,re,stat,struct
from pathlib import Path
MIB=1024*1024
COHORT="015870cf3f8a4237"
CAPSULE_SHA="9afbba49a38d673ff5a9dfeb1c2033c8126bdd06ab6cae48bb0e8fb9e0109774"
STOCK_SHA="f732b87f1265800bd8e94bfc8aa87abdda932f2f8a9698b9bb6ab933d10992f8"
MARKERS=(b"Using cgroup-v2 memory.events.local (Rodin experiment, NOT PSI)",
         b"Rodin: no bounded/mapped cgroup-v2 memory.events.local source")

def need(ok, why):
    if not ok: raise ValueError(why)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def elf(data):
    """Strict structural check, not proof of the private Android DSO closure."""
    need(64<=len(data)<=8*MIB and data[:7]==b"\x7fELF\x02\x01\x01","candidate_not_elf64_le")
    et,em,ver,entry,phoff,shoff,flags,eh,phes,phnum=struct.unpack_from("<HHIQQQIHHH",data,16)
    need(et==3 and em==183 and ver==1 and eh==64 and phes==56 and 0<phnum<=128
         and phoff>=64 and phoff+phnum*phes<=len(data),"candidate_not_aarch64_pie")
    interp=[];load=dynamic=False
    for i in range(phnum):
        pt,pf,off,vaddr,paddr,filesz,memsz,align=struct.unpack_from("<IIQQQQQQ",data,phoff+i*phes)
        need(off<=len(data) and filesz<=len(data)-off,"candidate_segment_out_of_file")
        if pt==1:
            need(filesz<=memsz,"candidate_invalid_load")
            load=True
        elif pt==2:dynamic=True
        elif pt==3:interp.append(data[off:off+filesz])
    need(load and dynamic and interp in ([b"/system/bin/linker64\0"],
        [b"/apex/com.android.runtime/bin/linker64\0"]),"candidate_not_dynamic_android_bionic")
    need(all(k in data for k in MARKERS),"candidate_missing_local_backend_markers")
    return {"arch":"aarch64","interpreter":interp[0][:-1].decode(),"backend":"memory.events.local"}

def candidate(root, sha):
    need(re.fullmatch("[0-9a-f]{64}",sha)!=None and sha!=STOCK_SHA,"candidate_sha_required_not_stock")
    need(root.resolve()==root and root.stat().st_uid==0 and not root.stat().st_mode&0o022,"untrusted_private_parent")
    p=root/("lmkd-"+sha+".elf")
    fd=os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        st=os.fstat(fd)
        need(stat.S_ISREG(st.st_mode) and st.st_uid==0 and not st.st_mode&0o222 and 0<st.st_size<=8*MIB,
             "candidate_not_immutable_private_regular_file")
        with os.fdopen(fd,"rb",closefd=False) as f:data=f.read(8*MIB+1)
    finally:os.close(fd)
    need(len(data)==st.st_size and digest(data)==sha,"candidate_hash_mismatch")
    elf(data)
    return data

def num(raw):
    if raw=="max":return None
    need(re.fullmatch(r"[0-9]{1,12}",raw or "")!=None,"unexpected_cgroup_number")
    return int(raw)

def limits(high,maxval,outer_high,outer_max,outer_swap):
    h,m,H,M,S=map(num,(high,maxval,outer_high,outer_max,outer_swap))
    need(all(x is not None for x in (h,m,H,M,S)) and S==0,"bounded_parent_no_swap_required")
    # Leave room for the already existing supervisor/monitor in the parent.
    need(128*MIB<=h<m<=1024*MIB and h+64*MIB<=H and m+64*MIB<=M
         and H<=M,"candidate_limits_not_strictly_inside_parent")
    return h,m

def config(h,m):
    # Do not specify .container.inner: per LXC docs that would hide these
    # thresholds in an outer cgroup while LMKD monitors the inner one.
    need(0<h<m<=1024*MIB,"invalid_guest_budget")
    return [f"lxc.cgroup2.memory.high = {h}",f"lxc.cgroup2.memory.max = {m}",
            "lxc.cgroup2.memory.swap.max = 0"]

def guest_budget(raw,h,m):
    """Expected exact readback: namespace path, type, high, max, swap, counters."""
    lines=raw.decode("ascii","strict").splitlines()
    need(len(lines)>=9 and lines[0]=="0::/","guest_cgroup_namespace_not_root")
    fields=lines[1].split()
    need(len(fields)>=10 and fields[3:5]==["/","/sys/fs/cgroup"] and "-" in fields
         and fields[fields.index("-")+1:fields.index("-")+2]==["cgroup2"],"guest_mounted_budget_not_cgroup2_root")
    need(lines[2:5]==[str(h),str(m),"0"],"guest_budget_readback_differs")
    events={}
    for line in lines[5:]:
        f=line.split()
        need(len(f)==2 and f[0] not in events and re.fullmatch(r"[a-z_]+",f[0]) is not None,"bad_local_counters")
        events[f[0]]=num(f[1]);need(events[f[0]] is not None,"unbounded_counter")
    need({"high","max","oom","oom_kill"}<=events.keys(),"missing_local_counters")
    return events
