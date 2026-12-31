#!/usr/bin/env python3
"""Fetch exactly one completed, pinned Actions receipt into a *new* private staging directory.
Hash outer ZIP and its manifest-bound inner tar. Copy exactly two regular ELF files from tar.
No installation; a physical trial requires a separate native lease/gate.
"""
import argparse, hashlib, json, os, pathlib, shutil, subprocess, tempfile, zipfile
from contextlib import closing
import tarfile
from importlib.machinery import SourceFileLoader
g=SourceFileLoader('kwin_abi',str(pathlib.Path(__file__).with_name('kwin-candidate-abi.py'))).load_module()
repo='Deivisan/rodin-mobile-shell';runid=52887404307
head='d28e557c29d55e3b21dfbcd1961f61600372ebce'
source='f5aab060c861f0961b747585da631d7bd781052d5096335af2afbec535daad2b'
member='kwin-linear-fallback-aarch64-alarm.tar.zst'
def api(path,**kwargs):
    cmd=['gh','api',f'repos/{repo}/actions/'+path]
    return subprocess.run(cmd,check=True,**kwargs)
def data(path):return json.loads(api(path,stdout=subprocess.PIPE).stdout)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def fetch(baseline,output):
    run=data(f'runs/{runid}');g.require(run['head_sha']==head,'unexpected source commit')
    g.require(run['status']=='completed' and run['conclusion']=='success','build not ready: '+str([run['status'],run['conclusion']]))
    arts=data(f'runs/{runid}/artifacts')['artifacts']
    matches=[a for a in arts if a['name']==f"kwin-linear-fallback-aarch64-alarm-{run['run_number']}" and not a['expired']]
    g.require(len(matches)==1,'expected exactly one unexpired artifact')
    a=matches[0]; g.require(a['digest'].startswith('sha256:') and a['workflow_run']['head_sha']==head,'artifact origin mismatch')
    g.require(not output.exists(),'output already exists')
    output.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.kwin-candidate-',dir=output.parent) as tmp:
        tmp=pathlib.Path(tmp)
        archive=tmp/'artifact.zip'
        with archive.open('xb') as f: api(f"artifacts/{a['id']}/zip",stdout=f)
        zipsha=digest(archive); g.require('sha256:'+zipsha==a['digest'],'outer artifact digest mismatch')
        with zipfile.ZipFile(archive) as z:
            wanted=['BUILDINFO','PACKAGES.txt','contract-test.txt','SHA256SUMS',member]
            for name in wanted:
                g.require(sum(x.filename==name for x in z.infolist())==1,'missing/ambiguous file: '+name)
                with z.open(name) as i,(tmp/name).open('xb') as o: shutil.copyfileobj(i,o)
        lines=(tmp/'SHA256SUMS').read_text().splitlines(); tarsha=digest(tmp/member)
        g.require(len(lines)==1 and lines[0].split()==[tarsha,member],'inner package digest mismatch')
        buildinfo=(tmp/'BUILDINFO').read_text()
        patch=pathlib.Path(__file__).resolve().parents[1]/'patches/kwin/0001-explicit-nested-linear-udmabuf.patch'
        g.require('source_sha256='+source in buildinfo and 'rodin_patch_sha256='+digest(patch) in buildinfo and 'arch=aarch64' in buildinfo,'BUILDINFO source/patch/ABI mismatch')
        elfroot=tmp/'candidate';elfroot.mkdir(mode=0o700)
        with subprocess.Popen(['zstd','-qdc',str(tmp/member)],stdout=subprocess.PIPE) as decomp:
            with closing(decomp.stdout), tarfile.open(fileobj=decomp.stdout,mode='r|') as t:
                for ent in t:
                    name=ent.name.removeprefix('./')
                    if name not in g.ELFS:continue
                    g.require(ent.isfile() and 0<ent.size<=128*1024*1024,'expected bounded regular ELF: '+name)
                    out=elfroot/name;out.parent.mkdir(mode=0o755,parents=True,exist_ok=True)
                    with t.extractfile(ent) as i,out.open('xb') as o:shutil.copyfileobj(i,o)
                    out.chmod(0o555)
                # tar ends at zero block; consume padding to avoid false SIGPIPE.
                while decomp.stdout.read(65536): pass
            g.require(decomp.wait()==0,'truncated zstd stream')
        receipt=g.validate(baseline,elfroot.resolve()); receipt.update(repository=repo,run_id=runid,head_sha=head,artifact_id=a['id'],zip_sha256=zipsha,tar_sha256=tarsha)
        (elfroot/'artifact-abi.json').write_text(json.dumps(receipt,indent=2)+'\n')
        shutil.copy2(tmp/'BUILDINFO',elfroot);shutil.copy2(tmp/'contract-test.txt',elfroot)
        # Publish atomically only after all checks succeed.
        os.rename(elfroot,output)
        print(json.dumps(receipt,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('baseline_root',type=pathlib.Path);p.add_argument('new_output',type=pathlib.Path);a=p.parse_args()
    try:fetch(a.baseline_root.resolve(),a.new_output.resolve())
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as ex:
        print(json.dumps({'result':'BLOCKED','reason':str(ex)}));raise SystemExit(2)
