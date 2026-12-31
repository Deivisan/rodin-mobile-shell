"""Collect licenses from the exact, checksum-verified Go module inputs."""
import json, pathlib, shutil, sys
out=pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
seen=set()
stream=sys.stdin.read().lstrip()
while stream:
    m,n=json.JSONDecoder().raw_decode(stream)
    stream=stream[n:].lstrip()
    m=m.get("Module")
    if not m or m.get("Main") or m["Path"] in seen: continue
    seen.add(m["Path"])
    root=pathlib.Path(m["Dir"])
    target=out/(m["Path"]+"@"+m["Version"])
    target.mkdir(parents=True,exist_ok=True)
    licenses=[p for p in root.iterdir() if p.is_file() and p.name.upper().startswith(("LICENSE","LICENCE","NOTICE","COPYING","PATENTS"))]
    if not licenses: raise SystemExit("Missing module notices: "+m["Path"])
    for p in licenses: shutil.copyfile(p,target/p.name)
