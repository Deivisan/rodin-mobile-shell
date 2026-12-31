pragma Singleton
import QtQuick
QtObject {
    readonly property color background: "#132034"
    readonly property color selection: "#114c66"
    readonly property color surface: "#253548"
    readonly property color accent: "#80d8ff"
    readonly property color foreground: "#eff4f8"
    readonly property string fontFamily: "DejaVu Sans"
    function radius(n) { return n }
}
