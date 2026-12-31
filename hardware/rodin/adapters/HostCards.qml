// Reusable Rodin view for Plasma Mobile and Omarchy/Quickshell. Parent feeds
// a NEW --cards stdout on panel open; call clear() on close, resume or exit.
import QtQuick
Column {
    id: panel
    property var cards: []
    signal refreshRequested()
    function clear() { expiry.stop(); cards = [] }
    function accept(stdout: string) {
        clear()
        try {
            const r = JSON.parse(stdout)
            if (r.schema !== "org.rodin.host-capabilities/1" || r.scope !== "host-readonly" ||
                    !Array.isArray(r.items)) return
            cards = r.items
            expiry.restart()
        } catch (e) { clear() }
    }
    onVisibleChanged: { clear(); if (visible) refreshRequested() }
    Timer { id: expiry; interval: 10000; onTriggered: panel.clear() }
    Repeater {
        model: panel.cards
        Text {
            required property var modelData
            textFormat: Text.PlainText
            color: palette.text
            text: modelData.title + ": " + modelData.text
        }
    }
}
