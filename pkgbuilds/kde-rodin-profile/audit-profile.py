#!/usr/bin/env python3
"""Audit extracted package bytes and actual fail-closed entry point, not runtime proof."""
import argparse
import importlib.machinery
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

def test(extracted, shared, source):
    root=extracted/'usr';share=root/'share/kde-rodin-profile'; cmd=root/'bin/kde-rodin'
    pkg=(extracted/'.PKGINFO').read_text()
    assert 'pkgname = kde-rodin-profile\n' in pkg and 'arch = aarch64\n' in pkg
    assert 'depend = kde-rodin-runtime=6.8.4.r81-1\n' in pkg
    assert 'depend = rodin-host-capabilities=0.1.0-1\n' in pkg
    assert not any(x.startswith(('provides = plasma','replaces = ','depend = plasma-mobile','depend = mesa\n')) for x in pkg.splitlines(keepends=True))
    paths={str(p.relative_to(extracted)) for p in extracted.rglob('*') if p.is_file() and not p.name.startswith('.')}
    common={p for p in subprocess.check_output(['tar','--zstd','-tf',str(shared)],text=True).splitlines() if not p.endswith('/') and not p.startswith('.')}
    assert not paths&common
    assert len(paths)==31 and all(p.startswith(('usr/share/kde-rodin-profile/','usr/share/licenses/kde-rodin-profile/','usr/share/applications/kde-rodin.desktop','usr/bin/kde-rodin')) for p in paths),paths
    for rel in (source/'source-map.txt').read_text().splitlines():
        assert (share/rel).read_bytes()==(source/Path(rel).name).read_bytes(),rel
        if rel.startswith('tools/'):
            assert (share/rel).stat().st_mode&0o111
    result=subprocess.run([str(cmd),'--doctor'],capture_output=True,text=True)
    assert result.returncode==1 and json.loads(result.stdout)['status']=='BLOCKED',result.stdout
    diag=subprocess.run([str(cmd),'--diagnostic'],capture_output=True,text=True)
    assert diag.returncode==1 and json.loads(diag.stdout)['status']=='BLOCKED',diag.stdout
    loader=importlib.machinery.SourceFileLoader('kderodin',str(cmd))
    spec=importlib.util.spec_from_loader(loader.name,loader); mod=importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    def rejected(runtime, expected):
        try:mod.verify_runtime(share,runtime)
        except ValueError as e:assert expected in str(e),(expected,e)
        else:raise AssertionError('invalid runtime accepted')
    with tempfile.TemporaryDirectory() as path:
        runtime=Path(path)/'bundle';runtime.mkdir()
        orig=share/'configs/plasma-rodin-profile'
        shutil.copyfile(orig/'profile.lock.json',runtime/'profile.lock.json')
        for rel in mod.CONTROL:
            out=runtime/rel;out.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(share/rel,out)
        (runtime/'config').mkdir()
        for p in orig.iterdir():
            if p.name!='profile.lock.json':shutil.copyfile(p,runtime/'config'/p.name)
        rejected(runtime,'missing exact private profile marker')
        for name,value in [('kde-rodin.enabled','KDE-Rodin\n'),('kde-rodin-qrc-handset.enabled','52924837511\n'),('kde-rodin-folio-home.enabled','first-use-only\n')]:
            (runtime/'config'/name).write_text(value)
        rejected(runtime,'runtime.erofs')
        (runtime/'tools/plasma-rodin-profile-child.sh').write_text('different')
        rejected(runtime,'control mismatch')
    print('PASS actual profile package: 31 files, shared contract collision=0, exclusive runtime dependency, no login/session service, exact payloads; missing runtime/markers/EROFS and changed controls rejected; HW NOT_TESTED.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('extracted',type=Path);p.add_argument('shared_package',type=Path)
    a=p.parse_args();test(a.extracted.resolve(),a.shared_package.resolve(),Path(__file__).resolve().parent)
