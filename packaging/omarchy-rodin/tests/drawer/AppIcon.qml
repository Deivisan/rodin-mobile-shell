// Fixture icon provider, intentionally no desktop icon theme or Quickshell.
import QtQuick
Rectangle {
    objectName: "fixtureIcon"
    property string name: ""
    property string icon: ""
    property bool framed: true
    property bool mono: false
    property bool pressed: false
    property bool found: false
    property string source: ""
    radius: 11; color: "#20354b"; border.color: "#5792ac"
    Text { anchors.centerIn: parent; text: parent.name.slice(0,1); color: "#d9f2fe"; font.pixelSize: 24; font.bold: true }
}
