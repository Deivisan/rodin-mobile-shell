#!/usr/bin/env python3
"""Fetch an exact free SONAME plan and prepare isolated ELF files for loader --list."""
import argparse, concurrent.futures,hashlib,io,json,re,subprocess,tarfile
from pathlib import Path
from resolve_lipstick import plan
PIN='85c03daabb27887638407f9b62a58c9f272b2dbad179548ee50911ee2536ff3e'
def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('metadata',type=Path);ap.add_argument('cache',type=Path);ap.add_argument('dest',type=Path)
    a=ap.parse_args();data=plan(a.metadata)
    blob=(json.dumps(data,sort_keys=True,indent=2)+'\n').encode()
    if hashlib.sha256(blob).hexdigest()!=PIN:raise ValueError('unexpected free plan')
    a.cache.mkdir(mode=0o700,exist_ok=True)
    a.dest.mkdir(mode=0o700,exist_ok=False)
    def fetch(pair):
        name,info=pair
        path=a.cache/(name+'.rpm')
        if not path.exists():
            temp=path.with_suffix('.partial')
            with temp.open('xb') as f:
                subprocess.run(['curl','--proto','=https','--proto-redir','=https','--fail','--silent','--show-error',
                                '--max-time','60',data['base_url']+'/'+info['path']],stdout=f,check=True)
            if sha(temp)!=info['sha256']: raise ValueError(name+' bad SHA256')
            temp.rename(path)
        if sha(path)!=info['sha256']:raise ValueError(name+' bad SHA256')
        return path
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        paths=list(pool.map(fetch,data['packages'].items()))
    lib=a.dest/'lib';lib.mkdir();arm='AArch64';mid=a.dest/'candidate'
    for path in paths:
        # Repack only in memory; read regular ELF payload files, not archive links,
        # privileged modes, arbitrary paths, RPM scripts, vendor QML/assets etc.
        raw=subprocess.check_output(['bsdtar','-cf','-','--format','pax','@'+str(path)])
        with tarfile.open(fileobj=io.BytesIO(raw),mode='r:') as tar:
            for m in tar:
                n=m.name.removeprefix('./')
                if not m.isreg():continue
                tag='simplecompositor' if n=='usr/bin/simplecompositor' else 'ld-linux-aarch64.so.1' if n=='lib/ld-linux-aarch64.so.1' else None
                if not tag and not re.fullmatch('(usr/)?lib64/[^/]+\\.so(\\.[^/]+)*',n):continue
                contents=tar.extractfile(m).read()
                if not contents.startswith(b'\x7fELF'):continue
                mid.write_bytes(contents)
                if arm not in subprocess.check_output(['readelf','-h',mid],text=True):raise ValueError('wrong architecture '+n)
                if tag:
                    dest=(a.dest if tag=='simplecompositor' else lib)/tag
                else:
                    dt=subprocess.check_output(['readelf','-d',mid],text=True)
                    so=re.search(r'\(SONAME\).*?\[([a-zA-Z0-9+_.-]+)\]',dt)
                    if not so: continue
                    dest=lib/so[1]
                if dest.exists() and dest.read_bytes()!=contents:raise ValueError('conflicting '+str(dest))
                dest.write_bytes(contents);dest.chmod(0o755)
    if mid.exists():mid.unlink()
    print('PASS:',len(paths),'verified RPMs;',len(list(lib.iterdir())),'ELFs in staging (not necessarily reachable)')
if __name__=='__main__':main()
