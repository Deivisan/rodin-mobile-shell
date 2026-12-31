#!/usr/bin/python3
import os,json,fcntl,subprocess,sys
from pathlib import Path
from datetime import datetime,timezone
base=Path(__file__).resolve().parent; mode=sys.argv[1] if len(sys.argv)>1 else "virtual-sw"
d=Path.home()/".local/state/rodin-swarm"; ident="DeiVao/plasma_mobile_audit"; mission="plasma-mobile-arm64-virtual"
def ts():return datetime.now(timezone.utc).isoformat()
def ledger(event,rc,state):
    with (d/"access-ledger.lock").open("a") as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        with (d/"access-ledger.jsonl").open("a") as out:
            out.write(json.dumps(dict(ts=ts(),event=event,target="deivihome",agent_id=ident,mission=mission,branch="none",mode="build-fast",cores=2,action=mode,exit_code=rc,state_after=state,next_safe_step="isolated bench only"))+"\n")
statefile=d/"deivihome-cores.json"
def change(acquire):
    with (d/"deivihome-cores.lock").open("a") as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        state=json.loads(statefile.read_text()); active=state["active"]
        if acquire:
            if any(x.get("agent_id")==ident for x in active):raise RuntimeError("agent already holds lease")
            if sum(x["cores"] for x in active)+2>state["budget"]:raise RuntimeError("PC core budget occupied")
            if state["heavy_build_holder"]:raise RuntimeError("heavy build underway")
            active.append(dict(agent_id=ident,mission=mission,cores=2,kind="fast",started_at=ts(),pid=os.getpid()))
        else:state["active"]=[x for x in active if x.get("agent_id")!=ident]
        tmp=statefile.with_name(statefile.name+f".tmp.{os.getpid()}"); tmp.write_text(json.dumps(state,indent=2)+"\n"); tmp.chmod(0o600); os.replace(tmp,statefile)
change(True); ledger("ACQUIRE",0,"leased only two PC logical CPUs")
rc=1
try:
    cpus=sorted(os.sched_getaffinity(0)); chosen=cpus[4:6] if len(cpus)>=6 else cpus[:2]
    with (base/f"smoke-{mode}.log").open("w") as log:
      rc=subprocess.run(["taskset","-c",",".join(str(x) for x in chosen),str(base/"smoke-nested.sh"),mode],stdout=log,stderr=subprocess.STDOUT).returncode
    print("smoke rc",rc)
finally:
    change(False);ledger("RELEASE",rc,"isolated process ended")
sys.exit(rc)
