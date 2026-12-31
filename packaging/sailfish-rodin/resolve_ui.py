#!/usr/bin/env python3
"""Offline release-locked RPM SAT plan; metadata only; no install/download operation."""
# SPDX-License-Identifier: MIT
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
import solv
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'research/sailfish-native'))
from validate import MANIFEST, C, checked, check_repo, verify_signature
TARGET = 'patterns-sailfish-ui'
REQUIRED = {TARGET, 'lipstick-jolla-home-qt5', 'jolla-settings', 'sailfishsilica-qt5', 'mce'}
def run(metadata):
    pin = json.loads(MANIFEST.read_text())['repos']['core']
    # Reject changed key, signature, repomd, primary, package list; no unsigned native-common.
    check_repo(metadata, 'core', pin)
    verify_signature(metadata, pin)
    xml = gzip.decompress(checked(metadata / 'core-primary.gz', pin['primary_sha256']))
    index = {}
    for pkg in ET.fromstring(xml):
        loc = pkg.find('c:location', C).attrib['href']
        if loc in index:
            raise ValueError(f'duplicate catalog location: {loc}')
        index[loc] = pkg
    pool = solv.Pool()
    pool.setdisttype(pool.DISTTYPE_RPM)
    pool.setarch('aarch64')
    repo = pool.add_repo('core')
    # Give libsolv exactly the authenticated bytes parsed above, not a second path lookup.
    import tempfile
    with tempfile.TemporaryFile() as tmp:
        import os
        tmp.write(xml); tmp.seek(0)
        fp = solv.xfopen_fd('core-primary.xml', os.dup(tmp.fileno()), 'r')
        if not repo.add_rpmmd(fp, None, 0):
            raise ValueError('libsolv rejected signed primary')
        del fp
    repo.internalize()
    pool.createwhatprovides()
    solver = pool.Solver()
    solver.set_flag(solver.SOLVER_FLAG_IGNORE_RECOMMENDED, 1)
    job = pool.Job(solv.Job.SOLVER_INSTALL | solv.Job.SOLVER_SOLVABLE_NAME, pool.str2id(TARGET))
    problems = solver.solve([job])
    if problems:
        raise ValueError('cannot solve: ' + '; '.join(map(str, problems)))
    rows = []
    for s in solver.transaction().newsolvables():
        loc, _ = s.lookup_location()
        p = index[loc]
        family = loc.split('/',1)[0]
        lic = p.findtext('c:format/r:license',namespaces=C)
        digest = p.find('c:checksum',C)
        if (s.arch not in ('aarch64','noarch') or family not in ('oss','non-oss') or
            not lic or digest.get('type') != 'sha256' or not re.fullmatch('[0-9a-f]{64}', digest.text or '') or
            str(s.lookup_checksum(solv.SOLVABLE_CHECKSUM)) != 'sha256:'+digest.text):
            raise ValueError(f'untrusted entry: {s.name}')
        size = p.find('c:size',C)
        rows.append(dict(name=s.name, evr=s.evr, arch=s.arch, distribution=family,
                         license=lic, sha256=digest.text, rpm_bytes=int(size.get('package')),
                         installed_header_bytes=int(size.get('installed'))))
    by_name = {r['name'] for r in rows}
    if not REQUIRED <= by_name or len(rows) != len(by_name):
        raise ValueError('missing UI or ambiguous package selection')
    if {'aliendalvik','waydroid'} & by_name:
        raise ValueError('unexpected Android runtime in baseline')
    rows.sort(key=lambda r:(r['name'],r['arch'],r['evr']))
    return dict(release='5.2.0.22', target=TARGET, arch='aarch64', source_sha256=pin['primary_sha256'],
                weak_dependencies=False, system_installed=False, disposition='SAT_METADATA_NOT_INSTALLABLE_RODIN_IMAGE',
                summary=dict(packages=len(rows), distribution=dict(sorted(Counter(r['distribution'] for r in rows).items())),
                             rpm_bytes=sum(r['rpm_bytes'] for r in rows),
                             installed_header_bytes=sum(r['installed_header_bytes'] for r in rows)),
                packages=rows)
if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('metadata',type=Path)
    print(json.dumps(run(p.parse_args().metadata),ensure_ascii=False,indent=2))
