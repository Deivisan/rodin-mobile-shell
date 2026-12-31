#!/usr/bin/env python3
"""Exercise the actual Rodin Statusbar.qml with a fixture context and no service backend."""
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickItem, QQuickView
from PySide6.QtTest import QTest

source = Path(sys.argv.pop(1)).resolve() / "src/qml"
app = QGuiApplication([])
scratch = tempfile.TemporaryDirectory(prefix="rodin-statusbar-test-")
base = Path(scratch.name)


def write(path, text):
    dest = base / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text)


for relative in ["Statusbar.qml", "RodinPanel.js", "statusbar/RodinHostReadout.qml"]:
    p = base / relative
    p.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(source / relative, p)
write("Nemo/qmldir", "module Nemo\nsingleton Theme 1.0 Theme.qml\n")
write("Nemo/Theme.qml", """pragma Singleton
import QtQuick
QtObject {
    property color backgroundColor: "#101819"
    property color textColor: "white"
}""")
for module in ("Nemo.Controls", "Amber.Mpris", "org.nemomobile.statusnotifier"):
    path = module.replace(".", "/")
    write(path + "/qmldir", "module " + module + "\nUnused 1.0 Unused.qml\n")
    write(path + "/Unused.qml", "import QtQuick\nQtObject {}")
write("org/nemomobile/lipstick/qmldir", """module org.nemomobile.lipstick
singleton Lipstick 1.0 Lipstick.qml
""")
write("org/nemomobile/lipstick/Lipstick.qml", """pragma Singleton
import QtQuick
QtObject { readonly property QtObject compositor: QtObject {
    property var topmostWindow: null
    property var homeWindow: null
    property int screenOrientation: Qt.PortraitOrientation
} }""")

# Prove the Arch profile never instantiates a legacy provider. These doubles
# stand in for each Nemo indicator, not the tested statusbar/readout.
legacy = ["BatteryIndicator", "PowerSaveModeIndicator", "SimIndicator", "DataStatusItem", "WifiIndicator",
          "BluetoothIndicator", "NfcIndicator", "LocationIndicator", "DeveloperModeIndicator", "USBModeIndicator"]
for name in legacy:
    write("statusbar/" + name + ".qml", f'import QtQuick\nItem {{ objectName: "legacy{name}"; width: 8; height: 10 }}')
write("statusbar/StatusbarItem.qml", "import QtQuick\nItem { property real iconSize; property string source }")

write("Harness.qml", """import QtQuick
Rectangle {
    color: "#111111"; width: 390; height: 868
    property var rodinHostStatus: QtObject {
        objectName: "source"
        property bool enabled: true
        property int battery: -1
        property bool wifi: false
    }
    Statusbar { objectName: "actualStatusbar" }
}""")


class Statusbar(unittest.TestCase):
    def test_actual_bar(self):
        view = QQuickView()
        view.engine().addImportPath(str(base))
        view.setSource(QUrl.fromLocalFile(str(base / "Harness.qml")))
        self.assertEqual([str(e.toString()) for e in view.errors()], [])
        view.show()
        QTest.qWait(30)
        self.addCleanup(view.close)
        root = view.rootObject()
        battery = root.findChild(QQuickItem, "rodinBattery")
        wifi = root.findChild(QQuickItem, "rodinWifi")
        fixture = root.property("rodinHostStatus")
        self.assertIsNotNone(battery)
        self.assertIsNotNone(wifi)
        self.assertFalse(battery.isVisible())
        self.assertFalse(wifi.isVisible())
        self.assertTrue(all(root.findChild(QQuickItem, "legacy" + n) is None for n in legacy))
        for level, link, expected in [(0, True, "0%"), (100, False, "100%"), (-1, False, ""), (101, True, "")]:
            fixture.setProperty("battery", level)
            fixture.setProperty("wifi", link)
            QTest.qWait(10)
            self.assertEqual(battery.property("text"), expected)
            self.assertEqual(wifi.isVisible(), link)
        fixture.setProperty("enabled", False)
        QTest.qWait(20)
        self.assertFalse(battery.isVisible())
        self.assertFalse(wifi.isVisible())
        self.assertTrue(all(root.findChild(QQuickItem, "legacy" + n) is not None for n in legacy))


unittest.main()
