#!/usr/bin/env python3
"""Stage an allowlisted Sailfish free-software prefix; no RPM transactions/scriptlets."""
import argparse, gzip, json, re, subprocess, sys
import xml.etree.ElementTree as ET
from pathlib import Path
from validate import MANIFEST, verify_signature, checked, check_repo
# Exact reviewed licenses + OSS repository. Never follow dependencies implicitly.
ALLOW = {
    "glibc":"LGPLv2+ and LGPLv2+ with exceptions and GPLv2+",
    "libffi":"BSD", "wayland":"MIT",
    "lipstick-qt5":"LGPLv2","lipstick-qt5-simplecompositor":"LGPLv2",
}
def selected(root):
    out={}
    for n,license in ALLOW.items():
        hits=[p for p in root if p.findtext('{*}name')==n]
        if len(hits)!=1: raise ValueError(f"{n}: ambiguous or missing")
        p=hits[0]
        href=p.find('{*}location').attrib['href']
        ck=p.find('{*}checksum')
        if (p.findtext('{*}arch')!='aarch64' or p.findtext('{*}format/{*}license')!=license
            or not re.fullmatch(r'oss/aarch64/[A-Za-z0-9_+~.%:-]+\.aarch64\.rpm',href)
            or ck.attrib['type']!='sha256' or not re.fullmatch('[a-f0-9]{64}',ck.text or '')):
            raise ValueError(f'{n}: refused architecture, license, source, or checksum')
        out[n]=(href,ck.text)
    return out
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('metadata',type=Path);ap.add_argument('output',type=Path)
    a=ap.parse_args()
    cfg=json.loads(MANIFEST.read_text())['repos']['core']
    check_repo(a.metadata,'core',cfg);verify_signature(a.metadata,cfg)
    raw=checked(a.metadata/'core-primary.gz',cfg['primary_sha256'])
    repos=selected(ET.fromstring(gzip.decompress(raw)))
    a.output.mkdir(mode=0o700,parents=False,exist_ok=False)
    for name,(ref,h) in sorted(repos.items()):
        path=a.output/(name+'.rpm')
        with path.open('xb') as dest:
            subprocess.run(['curl','--proto','=https','--proto-redir','=https','--fail','--silent','--show-error','--max-time','45',cfg['base_url']+'/'+ref],stdout=dest,check=True)
        checked(path,h)
        print(name,h,flush=True)
if __name__=='__main__':
    try:main()
    except (OSError,ET.ParseError,ValueError,subprocess.SubprocessError) as e:sys.exit(f'BLOCKED: {e}')
