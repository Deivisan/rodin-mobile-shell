#!/usr/bin/env python3
"""Offline, read-only ELF admission for the two KWin files in a private DSI trial.
Does not run target code, or install a distro package. Stdout is a public receipt.
"""
import argparse, hashlib, json, pathlib, re, subprocess
from collections import deque

ELFS = ('usr/bin/kwin_wayland', 'usr/lib/libkwin.so.6.8.4')
MARKER = b'KWIN_WAYLAND_UDMABUF_LINEAR_FALLBACK'
BASE_SHA = ('4670728ac878b2d9b6dbbb48baea1b75b1b0cbdd2df9c60344014ac74c734a6b',
            '3c827d6b5300a909ff67236f81f819a85e45e758d446d5cc7faee670426309f7')


def require(ok, why):
    if not ok:
        raise ValueError(why)


def elf(path):
    raw = path.read_bytes()
    require(raw[:6] == b'\x7fELF\x02\x01' and int.from_bytes(raw[18:20], 'little') == 183,
            'not AArch64 ELF64 little-endian: ' + path.name)
    def read(*flags):
        return subprocess.check_output(['readelf', '-W', *flags, str(path)], text=True,
                                       env={'LC_ALL':'C', 'PATH':'/usr/bin:/bin'})
    dyn = read('-d')
    searchpaths = re.findall(r'\((?:RUNPATH|RPATH)\).*?\[([^\]]+)\]', dyn)
    m = re.search(r'Build ID: ([0-9a-f]+)', read('-n'))
    require(m, 'no build id: ' + path.name)
    provided, imports = set(), set()
    for row in read('--dyn-syms').splitlines():
        col = row.split()
        if len(col) < 8 or not col[0].rstrip(':').isdigit() or col[4] not in {'GLOBAL', 'WEAK', 'UNIQUE'}:
            continue
        name = col[7]
        if col[6] == 'UND':
            if col[4] != 'WEAK':
                imports.add(name)
        elif col[5] in {'DEFAULT', 'PROTECTED'}:
            if '@@' in name:
                provided.add(name.split('@@', 1)[0])
            provided.add(name.replace('@@', '@'))
    return {'sha256':hashlib.sha256(raw).hexdigest(), 'build_id':m[1],
            'DT_NEEDED':sorted(re.findall(r'\(NEEDED\).*?\[([^\]]+)\]', dyn)),
            'SONAME':re.findall(r'\(SONAME\).*?\[([^\]]+)\]', dyn),
            'searchpaths':searchpaths, 'marker': MARKER in raw, 'provides':provided, 'imports':imports}


def under(root, rel):
    p=(root/rel).resolve()
    require(p.is_relative_to(root) and p.is_file(), 'missing/outside isolated candidate: ' + str(rel))
    return p


def validate(base, candidate):
    db = {}
    def get(p):
        if p not in db: db[p]=elf(p)
        return db[p]
    old, new = {}, {}
    for rel, sha in zip(ELFS, BASE_SHA):
        old[rel] = get(under(base,rel)); new[rel] = get(under(candidate,rel))
        a, b = old[rel],new[rel]
        require(not b['searchpaths'], 'unexpected RUNPATH/RPATH on candidate: '+rel)
        require(a['sha256'] == sha, 'known-good baseline drift: '+rel)
        require(b['DT_NEEDED'] == a['DT_NEEDED'] and b['SONAME'] == a['SONAME'],
                'SONAME/DT_NEEDED drift: '+rel)
        # Only the shared library provides a public ABI to other KWin modules.
        if a['SONAME']:
            missing = a['provides'] - b['provides']
            require(not missing, f'ABI exports removed from {rel}: {sorted(missing)[:10]}')
    require(any(row['marker'] for row in new.values()), 'opt-in patch absent in the two candidate files')
    libs = {}; supplies=set()
    def children(info, origin):
        search=[]
        for group in info['searchpaths']:
            for item in group.split(':'):
                if item.startswith('$ORIGIN') and (item=='$ORIGIN' or item.startswith('$ORIGIN/')):
                    search.append((origin / item[7:].lstrip('/')).resolve())
                elif item=='/usr/lib' or item.startswith('/usr/lib/'):
                    search.append((base / item.lstrip('/')).resolve())
                else:
                    raise ValueError('unsupported search path in dependency: '+item)
        for name in info['DT_NEEDED']:
            require('/' not in name and name not in ('.','..'), 'invalid dependency name')
            if name=='libkwin.so.6':
                yield name, under(candidate,ELFS[1])
                continue
            for d in search+[base/'usr/lib']:
                path=(d/name).resolve()
                if path.is_relative_to(base) and path.is_file():
                    yield name,path
                    break
            else: raise ValueError('unresolved dependency in baseline: '+name)
    todo=deque(children(new[ELFS[0]],base/'usr/bin'))
    while todo:
        name,path=todo.popleft()
        if name in libs:
            require(libs[name]['path']==path,'ambiguous resolution for '+name)
            continue
        info=get(path)
        libs[name]={'path':path}
        supplies |= info['provides']
        todo.extend(children(info, (base/'usr/lib') if name=='libkwin.so.6' else path.parent))
    for info in new.values(): supplies |= info['provides']
    for rel in ELFS:
        missing = new[rel]['imports']-supplies
        require(not missing, f'unresolved strong/versioned imports for {rel}: {sorted(missing)[:12]}')
    def summary(row):
        return {k:row[k] for k in ('build_id','sha256','SONAME','marker')}
    return {'result':'PASS','scope':'static candidate/ABI gate only; not a run or a physical DSI proof',
            'dependency_closure':len(libs), 'ELF':{p:{'baseline':summary(old[p]),'candidate':summary(new[p])} for p in ELFS}}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('baseline_root',type=pathlib.Path)
    p.add_argument('candidate_root',type=pathlib.Path);args=p.parse_args()
    try:
        print(json.dumps(validate(args.baseline_root.resolve(),args.candidate_root.resolve()),indent=2))
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        print(json.dumps({'result':'BLOCKED','reason':str(exc)}));raise SystemExit(2)
