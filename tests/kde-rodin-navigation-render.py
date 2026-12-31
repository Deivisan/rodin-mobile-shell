#!/usr/bin/env python3
"""Reproduce the #8 blank tutorial with the real upstream QML, PNGs and Qt software scenegraph."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PIN = '31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0'
UI = 'kcms/navigation/ui'
BG = (32, 35, 38)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def capture(ui, tmp, qml, width, height, button_mode, index, env):
    main = (ui/'main.qml').read_text()
    # Isolate the real tutorial ListView; the KCM/i18n, navigation setting and
    # Screen dimensions are host stand-ins, not changes to tutorial rendering.
    tutorial = main[main.index('        ListView {'):main.index('        Controls.PageIndicator {')].strip()
    tutorial = tutorial.replace('!ShellSettings.Settings.navigationPanelEnabled', '!testWindow.buttonMode')
    tutorial = tutorial.replace('Screen.width', 'testWindow.width').replace('Screen.height', 'testWindow.height')
    shader = 'import Qt5Compat.GraphicalEffects' if 'OpacityMask' in tutorial else ''
    procenv = dict(env)
    folder = ui/'host-probe.qml'
    png = tmp/'frame.png'
    code = '''import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
MASK_IMPORT
Window {
    id: testWindow
    width: FRAME_W; height: FRAME_H; visible: true; color: "#202326"
    property bool buttonMode: BUTTON_MODE
    Item { id: gestureSelectionCard; property int maximumWidth: testWindow.width }
    Rectangle {
        id: captureSurface
        width: testWindow.width
        height: tutorialView.height + 40
        color: testWindow.color
        ColumnLayout {
            anchors.fill: parent
            TUTORIAL_QML
        }
    }
    Component.onCompleted: {
        tutorialView.currentIndex = SLIDE_INDEX
        tutorialView.positionViewAtIndex(SLIDE_INDEX, ListView.Center)
    }
    Timer {
        interval: 300; running: true
        onTriggered: {
            console.log("VIEW", tutorialView.width, tutorialView.height, tutorialView.phoneWidth, tutorialView.phoneHeight, tutorialView.currentIndex)
            captureSurface.grabToImage(function(result) {
                if (!result.saveToFile(FRAME_FILE)) console.error("CAPTURE FAILED");
                Qt.quit()
            });
        }
    }
}
'''
    for token, value in {'FRAME_W':width,'FRAME_H':height,'BUTTON_MODE':str(button_mode).lower(), 'SLIDE_INDEX':index,
                         'MASK_IMPORT':shader, 'TUTORIAL_QML':tutorial, 'FRAME_FILE':json.dumps(str(png))}.items():
        code = code.replace(token, str(value))
    folder.write_text(code)
    if png.exists():
        png.unlink()
    proc = subprocess.run([qml, str(folder)], capture_output=True, text=True, env=procenv, timeout=12)
    if proc.returncode or not png.is_file():
        raise RuntimeError(proc.stderr)
    assert not re.search(r'Cannot open:|Error decoding:|Error loading:|Could not load', proc.stderr), proc.stderr
    match = re.search(r'VIEW (\d+) (\d+) (\d+) (\d+) (\d+)', proc.stderr)
    assert match,proc.stderr
    vw,vh,pw,ph,actual_index=map(int,match.groups())
    assert actual_index == index and 0 < pw < vw and 0 < ph < vh
    with Image.open(png) as img:
        im=img.convert('RGB')
        # The center card must contain visible foreground and multiple
        # colors (not a merely filled monochrome rectangle).
        patch=im.crop(((width-pw)//2, (im.height-vh)//2, (width+pw)//2, (im.height+vh)//2))
        colors=patch.getcolors(patch.width*patch.height)
        return {'mode':'buttons' if button_mode else 'gestures','slide':index,
                'screen':[width,height],'viewport':[vw,vh],'phone':[pw,ph],
                'foreground_px':sum(n for n, color in colors if color!=BG),'unique_colors':len(colors)}

def run(upstream, qml):
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)
        candidate=tmp/'candidate'
        subprocess.run([str(ROOT/'tools/kde-rodin-navigation-build.sh'),str(upstream),str(candidate)],check=True,stdout=subprocess.DEVNULL)
        baseline=tmp/'baseline';baseline.mkdir()
        archive=subprocess.Popen(['git','-C',str(upstream),'archive',PIN,UI],stdout=subprocess.PIPE)
        try:
            with tarfile.open(fileobj=archive.stdout,mode='r|') as tar:
                tar.extractall(baseline,filter='data')
        finally:
            archive.stdout.close()
            assert archive.wait()==0
        before=baseline/UI;after=candidate/'source'/UI
        assets={p.name:sha(p) for p in sorted((before/'images').iterdir())}
        assert len(assets)==6 and assets=={p.name:sha(p) for p in sorted((after/'images').iterdir())}
        # The two unused imports in TutorialPhone are absent from the host
        # dependency set. Removing these imports only (not effect/logic) from
        # the baseline harness lets real Qt5Compat OpacityMask run there.
        p=before/'TutorialPhone.qml'
        old=p.read_text()
        assert 'PlasmaComponents.' not in old and 'MultiEffect' not in old
        p.write_text(old.replace('import QtQuick.Effects\n','').replace('import org.kde.plasma.components 3.0 as PlasmaComponents\n',''))
        home=tmp/'home';home.mkdir()
        (home/'runtime').mkdir(mode=0o700)
        env={**os.environ,'HOME':str(home),'XDG_CACHE_HOME':str(home/'cache'),'XDG_CONFIG_HOME':str(home/'config'),
             'XDG_RUNTIME_DIR':str(home/'runtime'),'QT_QPA_PLATFORM':'offscreen','QT_QUICK_BACKEND':'software',
             'QT_QUICK_CONTROLS_STYLE':'Fusion','QT_SCALE_FACTOR':'1'}
        cases=[]
        for w,h in [(390,867),(444,986),(867,390)]:
            for mode in [True,False]:
                # All carrousel slides at nominal phone scale; first slide
                # likewise checked at the optional portrait + landscape sizes.
                for i in range(3 if w==390 else 1):
                    native = capture(before,tmp,qml,w,h,mode,i,env)
                    fixed = capture(after,tmp,qml,w,h,mode,i,env)
                    assert native['phone']==fixed['phone'], (native,fixed)
                    assert native['foreground_px']==0, native
                    assert fixed['foreground_px']>1000 and fixed['unique_colors']>30, fixed
                    cases.append({'original_mask':native,'clipped_view':fixed})
        # Only the intended upstream QML files and test harness changed.
        qt=subprocess.check_output([qml,'--version'],env=env,stderr=subprocess.STDOUT,text=True).strip()
        print(json.dumps({'scope':'Qt Quick software host offscreen; real tutorial/PNG, isolated from KCM, no ARM64 or DSI',
                          'qt':qt,'pinned_source':PIN,'unchanged_assets_sha256':assets,'cases':cases},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('upstream',type=Path)
    p.add_argument('--qml',default='qml6')
    a=p.parse_args();run(a.upstream.resolve(),a.qml)
