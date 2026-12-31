#!/usr/bin/env python3
"""Reproduce the candidate-only receipt on the two extracted, pinned CI artifacts."""
import argparse
import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
TOOL=ROOT/'tools/plasma-actiondrawer-abi.py'
spec=importlib.util.spec_from_file_location('admission',TOOL)
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test(previous, handset):
    def cli(*args):
        p=subprocess.run(['python3',str(TOOL),*map(str,args)],capture_output=True,text=True)
        return p.returncode,json.loads(p.stdout)
    a=mod.elf(previous/mod.MODULE/mod.PLUGIN);b=mod.elf(handset/mod.MODULE/mod.PLUGIN)
    assert a['sha256']=='d422bfc576da12e0d4788ce6ec31d7d9b53cbdae77b642daa9ab04a6568bfa8c'
    code,report=cli('--candidate-only',handset)
    assert code==0 and report['result']=='PINNED_CANDIDATE_ONLY'
    assert report['abi']==report['dsi']=='NOT_TESTED'
    assert b['sha256']==report['candidate_sha256'] and report['verified_files']==7
    before=previous/mod.MODULE;after=handset/mod.MODULE
    files=lambda p: {f.relative_to(p).as_posix():hashlib.sha256(f.read_bytes()).hexdigest()
                     for f in p.rglob('*') if f.is_file()}
    v1,v2=files(before),files(after)
    assert set(v1)==set(v2)
    assert {p for p in v1 if v1[p]!=v2[p]}==mod.HANDSET_QML|{mod.PLUGIN}
    assert all(a[k]==b[k] for k in ('DT_NEEDED','SONAME','searchpaths','provides'))
    assert a['imports']<b['imports']
    delta=b['imports']-a['imports']
    assert len(delta)==1 and next(iter(delta)).endswith('@Qt_6')
    bad,why=cli('--candidate-only',previous)
    assert bad==2 and why['result']=='BLOCKED'
    # v1 is a partial candidate, never a substitute for a baseline /usr.
    bad,why=cli('--handset',previous,handset)
    assert bad==2 and why['result']=='BLOCKED'
    print(json.dumps({**report,'removed_exports':0,'old_strong_imports':len(a['imports']),
                      'new_strong_import':next(iter(delta)),'changed_relative_to_v1':sorted(mod.HANDSET_QML|{mod.PLUGIN})},indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('previous',type=Path);p.add_argument('handset',type=Path);a=p.parse_args()
    test(a.previous.resolve(),a.handset.resolve())
