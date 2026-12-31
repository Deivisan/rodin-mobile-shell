import QtQuick
import QtQuick.Controls
ApplicationWindow {
 visible: true
 width: 380
 height: 550
 title: "Rodin isolated QA"
 Column {
 anchors.centerIn: parent
 Label { text: "Virtual client — lab only" }
 TextField { placeholderText: "Virtual keyboard test"; focus: true }
 }
}
