"""Only test Settings UI. Do not connect any user session, socket or biometric sensor."""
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

@unittest.skipUnless(UP,'provide pinned donor')
class SettingsFod(unittest.TestCase):
    def test_no_donor_service_or_credential_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            prepared=Path(tmp)/'out'
            subprocess.run([sys.executable,P/'prepare.py',UP,prepared],check=True)
            settings=(prepared/'overlay/mobile/settings/shell.qml').read_text()
            self.assertNotIn('SecurityPage {', settings)
            start=settings.index('            Flickable {\n                id: rodinSecurity')
            end=settings.index('            DisplayPage {',start)
            block=settings[start:end]
            for item in ('Process','Socket','TapHandler','MouseArea','TextInput','fingerprint.sock','SettingsRow','prefsSave','Timer','Quickshell','Connections','setcred'):
                self.assertNotIn(item,block)
            self.assertIn('root.panel === "security"',block)
            # No changes to the donor's lock enforcement or credential store.
            self.assertFalse((prepared/'overlay/mobile/LockScreen.qml').exists())
            if not QT: self.skipTest('Qt Quick runner unavailable')
            fixture=Path(tmp)/'fixture';shutil.copytree(P/'tests/fod',fixture)
            # Expose the shell's panel as a normal property via the test Window;
            # nothing else in the component changes.
            block=block.replace('id: rodinSecurity','id: rodinSecurity\n                property string currentPanel').replace('root.panel === "security"','currentPanel === "security"')
            (fixture/'SecurityCard.qml').write_text('import QtQuick\nimport QtQuick.Layouts\nimport "."\n'+block)
            test=fixture/'tst_fod.qml';test.write_text(test.read_text().replace('id: card;','id: card; currentPanel: root.panel;'))
            for name in ('qmldir','MobileTheme.qml'):shutil.copyfile(P/'tests/modal'/name,fixture/name)
            theme=fixture/'MobileTheme.qml';theme.write_text(theme.read_text().replace('    function radius(n)','    readonly property color secondary: "#9cb2c1"\n    function radius(n)'))
            runtime=Path(tmp)/'runtime';runtime.mkdir(mode=0o700)
            env={**os.environ,'QT_QPA_PLATFORM':'offscreen','QT_QUICK_BACKEND':'software','XDG_RUNTIME_DIR':str(runtime),'XDG_CACHE_HOME':str(Path(tmp)/'cache')}
            subprocess.run([QT,'-input',fixture,'-o','-,txt'],cwd=fixture,env=env,check=True,timeout=45)
