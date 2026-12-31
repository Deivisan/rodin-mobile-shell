// SPDX-License-Identifier: MIT
// Diagnostic only, not a mock Home or replacement system UI.
import QtQuick 2.2
import Sailfish.Silica 1.0 as SF
Item {
    width: 1
    height: 1
    Timer {
        interval: 200
        repeat: false
        running: true
        onTriggered: {
            var notch = SF.Screen.topCutout;
            var rect = notch && typeof notch.x === "number" &&
                       typeof notch.y === "number" && typeof notch.width === "number" &&
                       typeof notch.height === "number" ?
                       [notch.x, notch.y, notch.width, notch.height] : null;
            console.log("SAILFISH_RODIN_METRICS " + JSON.stringify({
                source: "Sailfish.Silica/1.0",
                screen: [SF.Screen.width, SF.Screen.height],
                topCutoutReported: rect,
                themePixelRatio: SF.Theme.pixelRatio,
                itemSizeSmall: SF.Theme.itemSizeSmall,
                iconSizeMedium: SF.Theme.iconSizeMedium
            }));
            Qt.quit();
        }
    }
}
