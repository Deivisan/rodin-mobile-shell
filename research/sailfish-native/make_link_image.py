#!/usr/bin/env python3
"""Build a read-only, temporary, reduced ELF-only filesystem; do not publish it."""
from pathlib import Path
import argparse,hashlib,os,re,subprocess
a=argparse.ArgumentParser(description=__doc__);a.add_argument('staging',type=Path)
a.add_argument('dest',type=Path);a.add_argument('image',type=Path);args=a.parse_args()
if args.image.exists(): raise ValueError('refusing to overwrite existing image')
args.dest.mkdir(mode=0o755);out=args.dest/'lib';out.mkdir()
probe=args.dest/'probe';here=Path(__file__).parent
subprocess.run(['aarch64-linux-gnu-gcc','-O2','-Wall','-Wextra','-Werror',here/'free_lipstick_link.c','-ldl','-o',probe],check=True)
app=args.staging/'simplecompositor';os.link(app,args.dest/'simplecompositor')
seen=set(); queue=[app,probe,args.staging/'lib/ld-linux-aarch64.so.1']
while queue:
    p=queue.pop()
    if p.name in seen:continue
    seen.add(p.name)
    if p.parent==args.staging/'lib':os.link(p,out/p.name)
    for n in re.findall(r'\(NEEDED\).*?\[([^\]]+)\]',subprocess.check_output(['readelf','-d',p],text=True)):
        if not re.fullmatch(r'[A-Za-z0-9+_.-]+',n):raise ValueError('unsafe SONAME '+n)
        q=args.staging/'lib'/n
        if not q.is_file():raise ValueError('unresolved '+n)
        queue.append(q)
# EROFS private staging only. Stable timestamps and UUID for comparable byte hashes.
subprocess.run(['mkfs.erofs','-T','0','-U','c3d0448b-9486-4dae-be80-48e979013dd7','-zlz4',args.image,args.dest],check=True)
subprocess.run(['fsck.erofs',args.image],check=True)
with args.image.open('rb') as f:print('SHA256',hashlib.file_digest(f,'sha256').hexdigest())
print(len(list(out.iterdir())),'loadable libraries incl loader;',args.image.stat().st_size,'bytes')
