#!/usr/bin/env python3
"""Exercise the shipped QML, with only Nemo theme and the compositor/window model doubled.

Usage: python test-overview.py /path/to/patched/glacier-home
Requires PySide6 Essentials. No display, network, phone or guest service needed.
"""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
from PySide6.QtCore import QPoint, QPointF, Qt, QUrl, qVersion
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickItem, QQuickView
from PySide6.QtTest import QTest

source = Path(sys.argv.pop(1)).resolve() / "src/qml/appswitcher"
app = QGuiApplication([])
scratch = tempfile.TemporaryDirectory(prefix="rodin-card-test-")
base = Path(scratch.name)


def write(path, text):
    out = base / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)


for name in ["RodinOverviewCard.qml", "SwitcherItem.qml"]:
    shutil.copy(source / name, base / name)
write("Nemo/qmldir", "module Nemo\nsingleton Theme 1.0 Theme.qml\n")
write("Nemo/Theme.qml", """pragma Singleton
import QtQuick
QtObject {
    function dp(v) { return v }
    readonly property color textColor: "#eff4f6"
    readonly property color backgroundColor: "#18232a"
    readonly property color accentColor: "#77c9ef"
}""")
write("Nemo/Controls/qmldir", "module Nemo.Controls\nUnused 1.0 Unused.qml\n")
write("Nemo/Controls/Unused.qml", "import QtQuick\nQtObject {}")
write("org/nemomobile/lipstick/qmldir", """module org.nemomobile.lipstick
singleton Lipstick 0.1 Lipstick.qml
WindowPixmapItem 0.1 WindowPixmapItem.qml
""")
write("org/nemomobile/lipstick/WindowPixmapItem.qml", """import QtQuick
Rectangle { property int windowId; color: "#288844" }""")
write("org/nemomobile/lipstick/Lipstick.qml", """pragma Singleton
import QtQuick
QtObject {
    readonly property QtObject compositor: QtObject {
        id: fakeCompositor
        property int lastClosed: -1
        property int lastFront: -1
        property int clientWideCalls: 0
        property bool live7: true
        property bool live8: true
        property bool allowRequest: true
        property bool autoRemove: false
        property bool xdg7: true
        readonly property QtObject client: QtObject {
            property int width: 390
            property int height: 868
            property int contentOrientation: Qt.PortraitOrientation
            property string title: "Native window"
            property bool xdg: fakeCompositor.xdg7
        }
        readonly property QtObject sibling: QtObject {
            property int width: 390
            property int height: 868
            property int contentOrientation: Qt.PortraitOrientation
            property string title: "Second window of same application"
            property bool xdg: true
        }
        function windowForId(id) { return id === 7 && live7 ? client : id === 8 && live8 ? sibling : null }
        function closeClientForWindowId(id) { clientWideCalls += 1; live7 = false; live8 = false }
        function canCloseWindow(window) { return !!window && window.xdg }
        function requestCloseWindow(id, expected) {
            if (!allowRequest || windowForId(id) !== expected || !canCloseWindow(expected)) return false
            lastClosed = id
            if (autoRemove && id === 7) live7 = false
            if (autoRemove && id === 8) live8 = false
            return true
        }
        function windowToFront(id) { lastFront = id }
    }
}""")
write("Harness.qml", """import QtQuick
import org.nemomobile.lipstick 0.1
Item {
    width: 290; height: 610
    property int activeWindow: 7
    property var model: ({window: activeWindow, icon: ""})
    readonly property int lastFront: Lipstick.compositor.lastFront
    readonly property int lastClosed: Lipstick.compositor.lastClosed
    property alias control: card.closeModel
    property int dismissedCount: 0
    readonly property bool siblingAlive: Lipstick.compositor.live8
    readonly property bool targetAlive: Lipstick.compositor.live7
    readonly property int clientWideCalls: Lipstick.compositor.clientWideCalls
    function setBehavior(allow, remove, xdg) {
        Lipstick.compositor.allowRequest = allow
        Lipstick.compositor.autoRemove = remove
        Lipstick.compositor.xdg7 = xdg
    }
    SwitcherItem { id: card; objectName: "testedCard"; anchors.fill: parent; appIcon: ""
        closeModel: Lipstick.compositor
        onDismissed: parent.dismissedCount += 1
    } // the provider belongs to Nemo, not input handling
}""")
write("Frame.qml", """import QtQuick
Item {
    width: 390; height: 868
    property real sw: 1920
    property real sh: 1080
    property real angle: 0
    RodinOverviewCard {
        id: frame; objectName: "actualFrame"; anchors.fill: parent; targetSize: 48
        surfaceWidth: parent.sw; surfaceHeight: parent.sh; surfaceAngle: parent.angle
        title: "<i>Plain client title cannot inject markup</i>"
        surfaceContent: [Rectangle { anchors.fill: parent; color: "#288844" }]
    }
}""")


class Overview(unittest.TestCase):
    def open(self, path):
        view = QQuickView()
        view.engine().addImportPath(str(base))
        view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
        view.setSource(QUrl.fromLocalFile(str(base / path)))
        self.assertEqual([str(e.toString()) for e in view.errors()], [])
        view.show()
        QTest.qWait(30)
        self.addCleanup(view.close)
        self.addCleanup(app.processEvents)
        return view, view.rootObject()

    def test_rotations_and_touch_target(self):
        view, root = self.open("Frame.qml")
        frame = root.findChild(QQuickItem, "actualFrame")
        surface = root.findChild(QQuickItem, "rodinCardSurface")
        button = root.findChild(QQuickItem, "rodinCardClose")
        for w, h in [(290, 610), (610, 235), (177, 295)]:
            view.resize(w, h)
            for sw, sh in [(1920, 1080), (390, 868)]:
                for angle in [0, 90, 180, 270, -90]:
                    with self.subTest(view=(w, h), source=(sw, sh), angle=angle):
                        for k, v in [('sw', sw), ('sh', sh), ('angle', angle)]:
                            root.setProperty(k, v)
                        QTest.qWait(5)
                        bounds = frame.property("previewBounds")
                        rw, rh = (sh, sw) if abs(angle) % 180 else (sw, sh)
                        self.assertAlmostEqual(bounds.width() / bounds.height(), rw / rh)
                        actual = surface.mapRectToItem(frame, surface.boundingRect())
                        for a, b in zip(actual.getRect(), bounds.getRect()):
                            self.assertAlmostEqual(a, b, places=3)
                        self.assertGreaterEqual(bounds.left(), -0.001)
                        self.assertGreaterEqual(bounds.top(), button.height())
                        self.assertLessEqual(bounds.right(), w + 0.001)
                        self.assertLessEqual(bounds.bottom(), h + 0.001)
                        self.assertEqual((button.width(), button.height()), (48, 48))
                        self.assertEqual(button.rotation(), 0)
        root.setProperty("sw", 0)
        self.assertEqual(frame.property("fit"), 0)
        self.assertEqual(frame.property("previewBounds").width(), 0)

    def test_real_delegate_tap_and_close(self):
        view, root = self.open("Harness.qml")
        surface = root.findChild(QQuickItem, "rodinCardSurface")
        # An actual rendered pixel, not a property comparison; client is a stand-in.
        mid = surface.mapToScene(QPointF(surface.width()/2, surface.height()/2)).toPoint()
        self.assertEqual(view.grabWindow().pixelColor(mid).name(), "#288844")
        QTest.mouseClick(view, Qt.LeftButton, Qt.NoModifier, mid)
        self.assertEqual(root.property("lastFront"), 7)
        self.assertEqual(root.property("lastClosed"), -1)
        button = root.findChild(QQuickItem, "rodinCardClose")
        hit = button.mapToScene(QPointF(2, 2)).toPoint()
        QTest.mouseClick(view, Qt.LeftButton, Qt.NoModifier, hit)
        QTest.qWait(210)  # upstream commit-to-close animation: 160 ms
        self.assertEqual(root.property("lastClosed"), 7)

    def click_close(self, view, root):
        button = root.findChild(QQuickItem, "rodinCardClose")
        QTest.mouseClick(view, Qt.LeftButton, Qt.NoModifier,
                         button.mapToScene(QPointF(3, 3)).toPoint())

    def test_live_surface_restored_after_timeout(self):
        view, root = self.open("Harness.qml")
        card = root.findChild(QQuickItem, "testedCard")
        self.click_close(view, root)
        QTest.qWait(1300)
        self.assertEqual(root.property("lastClosed"), 7)
        self.assertTrue(root.property("targetAlive"))
        self.assertTrue(root.property("siblingAlive"))
        self.assertFalse(card.property("closing"))
        self.assertGreater(card.opacity(), .99)
        self.assertEqual(root.property("dismissedCount"), 0)
        self.assertEqual(root.property("clientWideCalls"), 0)
        self.click_close(view, root)
        QTest.qWait(210)
        self.assertTrue(card.property("closing"))

    def test_refused_request_and_unsupported_surface(self):
        view, root = self.open("Harness.qml")
        card = root.findChild(QQuickItem, "testedCard")
        root.setBehavior(False, False, True)
        self.click_close(view, root)
        QTest.qWait(360)
        self.assertEqual(root.property("lastClosed"), -1)
        self.assertFalse(card.property("closing"))
        root.setBehavior(True, False, False)
        QTest.qWait(30)
        self.assertFalse(root.findChild(QQuickItem, "rodinCardClose").isEnabled())
        self.click_close(view, root)
        QTest.qWait(210)
        self.assertEqual(root.property("lastClosed"), -1)
        self.assertEqual(root.property("clientWideCalls"), 0)

    def test_one_of_two_surfaces_closed_only_selected(self):
        view, root = self.open("Harness.qml")
        root.setBehavior(True, True, True)
        self.click_close(view, root)
        QTest.qWait(1250)
        self.assertEqual(root.property("lastClosed"), 7)
        self.assertFalse(root.property("targetAlive"))
        self.assertTrue(root.property("siblingAlive"))
        self.assertEqual(root.property("clientWideCalls"), 0)

    def test_vertical_swipe_and_short_motion(self):
        view, root = self.open("Harness.qml")
        surface = root.findChild(QQuickItem, "rodinCardSurface")
        mid = surface.mapToScene(QPointF(surface.width()/2, surface.height()/2)).toPoint()
        QTest.mousePress(view, Qt.LeftButton, Qt.NoModifier, mid)
        QTest.mouseMove(view, mid + QPoint(0, -10), 5)
        QTest.mouseRelease(view, Qt.LeftButton, Qt.NoModifier, mid + QPoint(0, -10))
        QTest.qWait(210)
        self.assertEqual(root.property("lastClosed"), -1)
        QTest.mousePress(view, Qt.LeftButton, Qt.NoModifier, mid)
        for delta in (18, 35, 60, 92, 120, 170):
            QTest.mouseMove(view, mid + QPoint(0, -delta), 5)
        QTest.mouseRelease(view, Qt.LeftButton, Qt.NoModifier, mid + QPoint(0, -170))
        QTest.qWait(210)
        self.assertEqual(root.property("lastClosed"), 7)

    def test_row_reassigned_during_animation(self):
        view, root = self.open("Harness.qml")
        button = root.findChild(QQuickItem, "rodinCardClose")
        QTest.mouseClick(view, Qt.LeftButton, Qt.NoModifier, button.mapToScene(QPointF(4, 4)).toPoint())
        root.setProperty("activeWindow", 8)
        QTest.qWait(210)
        self.assertEqual(root.property("lastClosed"), -1)

    def test_horizontal_drag_never_dismisses(self):
        view, root = self.open("Harness.qml")
        surface = root.findChild(QQuickItem, "rodinCardSurface")
        mid = surface.mapToScene(QPointF(surface.width()/2, surface.height()/2)).toPoint()
        QTest.mousePress(view, Qt.LeftButton, Qt.NoModifier, mid)
        for x, y in [(15, 2), (38, 10), (70, -20)]:
            QTest.mouseMove(view, mid + QPoint(x, y), 5)
        QTest.mouseRelease(view, Qt.LeftButton, Qt.NoModifier, mid + QPoint(70, -20))
        QTest.qWait(210)
        self.assertEqual(root.property("lastClosed"), -1)
        self.assertEqual(root.property("lastFront"), -1)

    def test_keyboard_close(self):
        view, root = self.open("Harness.qml")
        button = root.findChild(QQuickItem, "rodinCardClose")
        button.forceActiveFocus()
        QTest.keyClick(view, Qt.Key_Space)
        QTest.qWait(210)
        self.assertEqual(root.property("lastClosed"), 7)
        self.assertEqual(root.property("lastFront"), -1)


if __name__ == "__main__":
    print("Qt " + qVersion() + "; offscreen/software; mocked compositor, physical HW NOT_TESTED")
    unittest.main()
