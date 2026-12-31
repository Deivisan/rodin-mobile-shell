#!/usr/bin/env python3
"""Prepare only four statically admitted KDE-Rodin components; no install or exec."""
import argparse, hashlib, io, json, pathlib, subprocess, tarfile, zipfile
SOURCES={
  52981647505:('kde-rodin-components-aarch64-alarm-9.zip','53d49588606b5171167eb5646c044e646e2be97c904d90e730ac1109bd4a649e','five-targets-abi.json','1a1eb3479b7a10ee8ffbb6938f89f9abb8da1321c9f7b1d7405af2f91fc72b47'),
  52983318134:('kde-rodin-components-linker-aarch64-alarm-10.zip','9623ca27771d1b6c0f8823723ffdcd706aa9524ac1cbaa52ea7f220c0113762b','two-targets-abi.json','2a4a78bf1e23c5c2ca8a6273eb5d99fa4b3a6dd4aa67a9c5428345c2f112782b')}
TARGETS={'navigation':52981647505,'folio':52981647505,'settings':52983318134,'colors':52983318134}
def sha(raw): return hashlib.sha256(raw).hexdigest()
def need(ok,msg):
    if not ok: raise ValueError(msg)
def write(p,data,mode=0o644):
    need(not p.exists(),'output collision '+str(p))
    p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data); p.chmod(mode)
def stage(artifacts, repo, dest):
    need(not dest.exists(), 'output exists')
    opened={}; receipts={}
    for run,(zipname,zipsha,recname,recsha) in SOURCES.items():
        zp=artifacts/zipname; rec=(artifacts/recname).read_bytes()
        need(sha(zp.read_bytes())==zipsha and sha(rec)==recsha,'source/receipt digest mismatch')
        d=json.loads(rec); need(d['run_id']==run and d['zip_sha256']==zipsha and d['dsi']=='NOT_TESTED','receipt drift')
        receipts[run]=d
        z=zipfile.ZipFile(zp); need(z.testzip() is None,'corrupt archive')
        opened[run]=z
    manifest={'package':'kde-rodin-components','version':'6.8.4.r155-1','requires_runtime':'kde-rodin-runtime=6.8.4.r81-1','scope':'PRIVATE_OVERLAY_ONLY','activation':'NONE','hardware':'NOT_TESTED','dsi':'NOT_TESTED','targets':{}}
    for run,(_,_,recname,_) in SOURCES.items():
        write(dest/'share'/recname,(artifacts/recname).read_bytes())
        for filename in ['BUILDINFO','PACKAGES.txt','STATUS','SHA256SUMS']:
            write(dest/'share'/str(run)/filename,opened[run].read(filename))
    for name,run in TARGETS.items():
        z=opened[run]; row=receipts[run]['targets'][name]
        need(row['abi']=='PASS_STATIC_EXACT_BASELINE' and row['status']=='VERIFIED_COMPILED_CANDIDATE','not admitted '+name)
        rel=row['path']; raw=z.read(name+'/'+name+'-aarch64-alarm.tar.zst')
        need(sha(raw)==z.read(name+'/SHA256SUMS').decode().split()[0],'tar checksum mismatch')
        contents=subprocess.run(['zstd','-d','-q','-c'],input=raw,stdout=subprocess.PIPE,check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(contents),mode='r:') as t:
            entries=t.getmembers()
            need(len(entries)==1 and entries[0].name==rel and entries[0].isfile() and entries[0].mode==0o755,'tar member mismatch')
            payload=t.extractfile(entries[0]).read()
        need(sha(payload)==row['candidate_sha256'] and payload[:6]==b'\x7fELF\x02\x01' and int.from_bytes(payload[18:20],'little')==183,'ELF validation failure')
        write(dest/'overlay'/rel,payload,0o755)
        meta=z.read(name+'/BUILDINFO')
        m=dict(line.split('=',1) for line in meta.decode().splitlines())
        need(m['source_commit']==row['source_commit'] and m['patch_sha256']==row['patch_sha256'],'source or patch mismatch')
        patch=repo/m['patch']; need(patch.is_file() and sha(patch.read_bytes())==row['patch_sha256'],'patch missing/mismatching')
        write(dest/'share'/name/'BUILDINFO',meta)
        write(dest/'share'/name/patch.name,patch.read_bytes())
        for member in z.namelist():
            if member.startswith((name+'/upstream-licenses/',name+'/licenses/')) and not member.endswith('/'):
                tail=pathlib.PurePosixPath(member).parts
                need(len(tail)==3 and '..' not in tail and tail[-1] not in ('.','..'),'license path outside')
                write(dest/'licenses'/name/tail[1]/tail[2],z.read(member))
        manifest['targets'][name]={'run_id':run,'path':rel,'candidate_sha256':row['candidate_sha256'],
             'baseline_sha256':row['baseline_sha256'],'strong_imports_resolved':row['strong_imports_resolved'],
             'closure_libraries':row['closure_libraries'],'baseline_exports_retained':row['baseline_exports_retained'],
             'closure_manifest_sha256':row['closure_manifest_sha256'],'source':m['source'],
             'source_commit':row['source_commit'],'patch_sha256':row['patch_sha256'],'abi':row['abi']}
    about=receipts[52981647505]['targets']['about']
    need(about['abi']=='BLOCKED' and 'missing exact baseline' in about['reason'],'About state drift')
    manifest['excluded']={'about':{'run_id':52981647505,'candidate_sha256':about['candidate_sha256'],'reason':about['reason'],'included':False}}
    write(dest/'share'/'manifest.json',(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode())
    write(dest/'licenses'/'NOTICE',b'Compiled KDE-Rodin private overlay, four exact source-pinned candidates. See per-target upstream licenses and source/patch data under /usr/share/kde-rodin-components. Original Navigation assets CC-BY-SA 4.0, attribution in licenses/navigation/licenses. About Device is explicitly excluded. No global replacement or activation.\n')
    rows=[]
    for f in sorted(dest.rglob('*')):
        if f.is_file(): rows.append(sha(f.read_bytes())+'  '+f.relative_to(dest).as_posix())
    write(dest/'SHA256SUMS',('\n'.join(rows)+'\n').encode())
    for z in opened.values(): z.close()
    print(json.dumps(manifest,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('artifacts',type=pathlib.Path);p.add_argument('repository',type=pathlib.Path);p.add_argument('destination',type=pathlib.Path)
    a=p.parse_args();stage(a.artifacts,a.repository,a.destination)
