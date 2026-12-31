#!/usr/bin/env python3
"""Add only the offscreen QPA and the two open QML imports used by the upstream example."""
import argparse,gzip,subprocess,xml.etree.ElementTree as ET
from pathlib import Path
from stage_free import checked, check_repo,verify_signature,MANIFEST
from resolve_lipstick import eligible
import json
a=argparse.ArgumentParser();a.add_argument('metadata',type=Path);a.add_argument('cache',type=Path)
a.add_argument('prefix',type=Path);v=a.parse_args()
cfg=json.loads(MANIFEST.read_text())['repos']['core'];check_repo(v.metadata,'core',cfg);verify_signature(v.metadata,cfg)
root=ET.fromstring(gzip.decompress(checked(v.metadata/'core-primary.gz',cfg['primary_sha256'])))
wanted={'qt5-plugin-platform-offscreen':('024bb16ad6e06a88f94b4747ab39d930534a2f7dd736e900514b0f93839f5c46',{'./usr/lib64/qt5/plugins/platforms/libqoffscreen.so':'plugins/platforms/libqoffscreen.so'}),
'qt5-qtdeclarative-import-qtquick2plugin':('f6e02cc2cd49e9a0110c4f439dab231d0149b294f4d4df3d6c38698ba3f32739',{'./usr/lib64/qt5/qml/QtQuick.2/libqtquick2plugin.so':'qml/QtQuick.2/libqtquick2plugin.so','./usr/lib64/qt5/qml/QtQuick.2/qmldir':'qml/QtQuick.2/qmldir'}),
'lipstick-qt5':('432af51b854964615a763ca07f4e6b4f9941f0a62ca75a882b88f87f7348a9e3',{'./usr/lib64/qt5/qml/org/nemomobile/lipstick/liblipstickplugin.so':'qml/org/nemomobile/lipstick/liblipstickplugin.so','./usr/lib64/qt5/qml/org/nemomobile/lipstick/qmldir':'qml/org/nemomobile/lipstick/qmldir'}),
'lipstick-qt5-simplecompositor':('aef9a5c07289225b90c1d170730267a593644fed50fafa98320e47be7eddee19',{'./usr/share/lipstick/simplecompositor/simplecompositor.qml':'simplecompositor.qml'})}
for n,(h,files) in wanted.items():
    hits=[p for p in root if p.findtext('{*}name')==n]
    if len(hits)!=1 or not eligible(hits[0]) or hits[0].findtext('{*}checksum')!=h:raise ValueError('not a pinned OSS package: '+n)
    rpm=v.cache/(n+'.rpm')
    if not rpm.exists():
        with rpm.open('xb') as f:
            subprocess.run(['curl','--proto','=https','--proto-redir','=https','--fail','--silent','--show-error',
                    '--max-time','45',cfg['base_url']+'/'+hits[0].find('{*}location').attrib['href']],stdout=f,check=True)
    checked(rpm,h)
    for src,target in files.items():
        d=v.prefix/target;d.parent.mkdir(exist_ok=True,parents=True)
        with d.open('xb') as f:subprocess.run(['bsdtar','-xOf',rpm,src],stdout=f,check=True)
        if not d.stat().st_size:raise ValueError('empty file '+target)
