"""Render pinned before/after drawer layout fragments; no access to desktop or hardware."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


P = Path(__file__).resolve().parents[1]
UP = os.environ.get('RODIN_OMARCHY_UPSTREAM')
QT = os.environ.get('RODIN_QMLTESTRUNNER')

def grid(shell):
    start=shell.index('                                GridLayout {\n                                    // Framed:')
    end=shell.index('                            }\n                        }\n                    }\n                }\n            }\n            DrawerPull',start)
    return shell[start:end]

@unittest.skipUnless(UP and QT,'provide the pinned source and Qt 6 Quick Test')
class DrawerFit(unittest.TestCase):
    def test_compared_in_qt(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); prepared=root/'profile'; fixture=root/'fixture'
            subprocess.run([sys.executable,P/'prepare.py',UP,prepared],check=True)
            shutil.copytree(P/'tests/drawer',fixture)
            source=prepared/'overlay/mobile/shell.qml'; after=source.read_text()
            start=after.index('                    QQC.ScrollIndicator.vertical: QQC.ScrollIndicator {')
            end=after.index('                    // Android 12',start)
            indicator=after[start:end].replace('id: drawerScroll;', 'id: drawerScroll; objectName: "indicatorFixture";')
            template=(fixture/'viewport.txt').read_text()
            (fixture/'After.qml').write_text(template.replace('@GRID@',grid(after)).replace('@INDICATOR@',indicator))
            home=(prepared/'overlay/mobile/HomeScreen.qml').read_text(); start=home.index('        Text {\n            visible: !tile.isWidget && home.layout.labels');end=home.index('        // In the framed style every widget',start)
            (fixture/'HomeLabel.qml').write_text((fixture/'label.txt').read_text().replace('@LABEL@',home[start:end]))
            subprocess.run(['patch','--batch','--fuzz=0','-R','-p1','-i',str(P/'0010-drawer-fit.patch')],cwd=prepared,check=True,stdout=subprocess.DEVNULL)
            (fixture/'Before.qml').write_text(template.replace('@GRID@',grid(source.read_text())).replace('@INDICATOR@',''))
            shutil.copyfile(P/'tests/modal/qmldir',fixture/'qmldir')
            theme=(P/'tests/modal/MobileTheme.qml').read_text().replace('    function radius(n)','    readonly property bool framed: true\n    readonly property bool monoIcons: false\n    function radius(n)')
            (fixture/'MobileTheme.qml').write_text(theme)
            runtime=root/'runtime';runtime.mkdir(mode=0o700)
            env={**os.environ,'QT_QPA_PLATFORM':'offscreen','QT_QUICK_BACKEND':'software','XDG_RUNTIME_DIR':str(runtime),'XDG_CACHE_HOME':str(root/'cache')}
            subprocess.run([QT,'-input',fixture,'-o','-,txt'],cwd=root,env=env,check=True,timeout=45)
            if dest:=os.environ.get('RODIN_DRAWER_CAPTURE'):
                with Path(dest).open('xb') as out, (root/'drawer-fit.png').open('rb') as image:
                    shutil.copyfileobj(image,out)
