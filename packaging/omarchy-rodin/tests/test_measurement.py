"""UI gate only: never run the throughput client, power adapter, or any phone service."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

P=Path(__file__).resolve().parents[1]
UP=os.environ.get('RODIN_OMARCHY_UPSTREAM')
QT=os.environ.get('RODIN_QMLTESTRUNNER')

@unittest.skipUnless(UP,'provide the pinned donor')
class SessionMeasurement(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.out=self.root/'stage'
        subprocess.run([sys.executable,P/'prepare.py',UP,self.out],check=True)
        self.m=self.out/'overlay/mobile'

    def test_live_paths_and_menu_without_reboot_helper(self):
        self.assertIn('linkReady: root.speedOpen && root.wifiAllows(root.wifi, "speed")',(self.m/'settings/shell.qml').read_text())
        self.assertIn('linkReady: shade.opened && shade.detail === "speedtest"',(self.m/'NotificationShade.qml').read_text())
        menu=(self.m/'PowerMenu.qml').read_text()
        for term in ('bin/omarchy-mobile-power-menu','menu.restart','id: capabilities','id: reboot'):
            self.assertNotIn(term,menu)
        self.assertIn('Reinício e bootloader não estão habilitados',menu)
        self.assertIn('recordRequested()',menu)
        self.assertIn('screenshotRequested()',menu)

    @unittest.skipUnless(QT,'provide Qt 6 Quick Test')
    def test_qt_component_transport_stubbed(self):
        fixture=self.root/'fixture';shutil.copytree(P/'tests/measurement',fixture)
        for src in ('kit/SpeedGauge.qml','TouchButton.qml'):shutil.copyfile(self.m/src,fixture/Path(src).name)
        view=(self.m/'kit/SpeedTestView.qml').read_text()
        i=view.index('    Process {');j=view.index('    Text {',i)
        # Only replace Quickshell transport: real QML state handlers, visibility,
        # buttons and gauges, with no external process or live connection.
        stub='''    QtObject { id: proc; property bool running: false }
    function fixtureFinish(code) { proc.running=false; endRun(code); }
'''
        (fixture/'SpeedTestView.qml').write_text((view[:i]+stub+view[j:]).replace('import Quickshell\n','').replace('import Quickshell.Io\n',''))
        shutil.copyfile(P/'tests/modal/qmldir',fixture/'qmldir')
        theme=(P/'tests/modal/MobileTheme.qml').read_text().replace('    function radius(n)','    readonly property color muted: "#303644"\n    readonly property color secondary: "#a6b0b3"\n    function radius(n)')
        (fixture/'MobileTheme.qml').write_text(theme)
        runtime=self.root/'runtime';runtime.mkdir(mode=0o700)
        env={**os.environ,'QT_QPA_PLATFORM':'offscreen','QT_QUICK_BACKEND':'software','XDG_RUNTIME_DIR':str(runtime),'XDG_CACHE_HOME':str(self.root/'cache')}
        subprocess.run([QT,'-input',fixture,'-o','-,txt'],cwd=fixture,env=env,check=True,timeout=45)
