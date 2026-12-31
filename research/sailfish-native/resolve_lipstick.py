#!/usr/bin/env python3
"""Resolve exact 64-bit library capabilities of the free simplecompositor; NOT an RPM solver."""
import argparse, collections, gzip,json,re
import xml.etree.ElementTree as ET
from pathlib import Path
from validate import MANIFEST,verify_signature,check_repo,checked
from stage_free import ALLOW
OK_LICENSES = set(ALLOW.values()) | set("""(LGPLv2 or LGPLv3) with exception or GPLv3 or Qt Commercial
ASL 2.0
BSD OR GPLv2
BSD and GPLv2+
BSD and LGPLv2
BSD-3-Clause
FTL or GPLv2+
GPLv2+
GPLv2+ or AFL
GPLv3+ and GPLv3+ with exceptions and GPLv2+ with exceptions and LGPLv2+ and BSD
LGPLv2 with exception or GPLv3 or Qt Commercial
LGPLv2 with exception or LGPLv3 or GPLv3 or Qt Commercial
LGPLv2+
LGPLv2+ and BSD
LGPLv2+ and BSD and Public Domain
LGPLv2+ and MIT
MIT and UCD and Public Domain
OpenSSL
Public Domain
zlib
zlib and Boost""".splitlines())
def eligible(p):
    return (p.findtext('{*}arch') == 'aarch64'
            and p.findtext('{*}format/{*}license') in OK_LICENSES
            and re.fullmatch(r'oss/aarch64/[A-Za-z0-9_+~.%:-]+\.aarch64\.rpm',p.find('{*}location').attrib['href'])
            and p.find('{*}checksum').attrib['type']=='sha256'
            and re.fullmatch('[a-f0-9]{64}',p.findtext('{*}checksum')))
def plan(metadata):
    cfg=json.loads(MANIFEST.read_text())['repos']['core']
    check_repo(metadata,'core',cfg);verify_signature(metadata,cfg)
    root=ET.fromstring(gzip.decompress(checked(metadata/'core-primary.gz',cfg['primary_sha256'])))
    by={};idx=collections.defaultdict(set)
    for p in root:
        if not eligible(p):continue
        n=p.findtext('{*}name')
        if n in by:raise ValueError('duplicate package '+n)
        by[n]=p
        for e in p.findall('{*}format/{*}provides/{*}entry'):
            idx[e.attrib['name']].add(n)
    out={}; queue=['lipstick-qt5-simplecompositor']
    while queue:
        n=queue.pop()
        if n in out:continue
        p=by[n];out[n]=dict(sha256=p.findtext('{*}checksum'), path=p.find('{*}location').attrib['href'], license=p.findtext('{*}format/{*}license'), bytes=int(p.find('{*}size').attrib['package']))
        for e in p.findall('{*}format/{*}requires/{*}entry'):
            s=e.attrib['name']
            if not ('.so' in s and s.endswith('()(64bit)')):continue
            prov=idx[s]
            if s=='libsystemd.so.0()(64bit)' and prov=={'systemd-mini-libs','systemd-libs'}:prov={'systemd-libs'}
            if len(prov)!=1:raise ValueError(f'{n} requires unique open provider for {s}, got {sorted(prov)}')
            queue.extend(prov)
    return {'release':json.loads(MANIFEST.read_text())['release'],'base_url':cfg['base_url'],'scope':'unversioned SONAME capabilities only; NOT package/scriptlet/QML closure','packages':dict(sorted(out.items()))}
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('metadata',type=Path)
    print(json.dumps(plan(ap.parse_args().metadata),sort_keys=True,indent=2))
