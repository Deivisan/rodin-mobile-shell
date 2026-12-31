#!/usr/bin/env python3
"""Resolve DT_NEEDED also for dynamically loaded plugins, not only main program."""
import argparse,os,re,subprocess
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('staging',type=Path);ap.add_argument('prefix',type=Path);a=ap.parse_args()
def refs(p):return re.findall(r'\(NEEDED\).*?\[([^\]]+)\]',subprocess.check_output(['readelf','-d',p],text=True))
todo=list((a.prefix/'plugins').rglob('*.so'))+list((a.prefix/'qml').rglob('*.so'))+list((a.prefix/'dri').glob('*.so'))
seen=set();added=[]
while todo:
    p=todo.pop()
    if p in seen:continue
    seen.add(p)
    for n in refs(p):
        if not re.fullmatch(r'[A-Za-z0-9+_.-]+',n):raise ValueError('unsafe SONAME '+n)
        out=a.prefix/'lib'/n
        if not out.is_file():
            src=a.staging/'lib'/n
            if not src.is_file(): raise ValueError('unresolved '+n)
            os.link(src,out);added.append(n)
        todo.append(out)
print(len(added),'new dependencies of runtime-loaded plugins:',', '.join(sorted(added)))
