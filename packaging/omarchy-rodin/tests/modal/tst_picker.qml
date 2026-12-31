import QtQuick
import QtTest

Rectangle {
    id: host
    width: 390; height: 868; color: "#ff00ff" // deliberately recognisable underlying app
    property int behind: 0
    property string chosen: ""
    readonly property string longName: "Fonte de acessibilidade com nome extenso e tamanho ajustável para leitura"
    MouseArea { anchors.fill: parent; onClicked: host.behind++ }
    ChoicePicker {
        id: picker
        duration: 0
        title: "Fonte"
        options: [{value:"a", label:host.longName}, {value:"b", label:"Sans"}]
        current: "a"
        onChosen: value => host.chosen = value
    }
    SignalSpy { id: spy; target: picker; signalName: "closed" }
    TestCase {
        name: "OmarchyPicker"
        when: windowShown
        function byText(item, value) {
            if (item.text === value) return item;
            for (const child of item.children) {
                const found = byText(child, value);
                if (found) return found;
            }
            return null;
        }
        function init() {
            host.width = 390; host.height = 868;
            picker.duration = 0; picker.open = false;
            host.behind = 0; host.chosen = ""; spy.clear();
            picker.open = true;
            tryCompare(picker, "visible", true);
            waitForRendering(host);
        }
        function test_solid_scrim() {
            const image = grabImage(host);
            compare(image.pixel(4,4), Qt.color("#132034"));
            image.save("picker-390x868.png"); // fixture workdir, isolated by Python
        }
        function test_dismiss_no_click_through() {
            mouseClick(host,4,4);
            tryCompare(picker,"open",false); compare(host.behind,0); compare(host.chosen,""); compare(spy.count,1);
        }
        function test_touch_selects_once() {
            const second = byText(picker,"Sans");
            verify(second !== null);
            const p = second.mapToItem(host, 5, second.height/2);
            touchEvent(host).press(0,host,p.x,p.y).commit().release(0,host,p.x,p.y).commit();
            tryCompare(host,"chosen","b"); tryCompare(picker,"open",false);
            compare(host.behind,0); compare(spy.count,1);
        }
        function test_label_never_overlaps_badge_data() {
            return [{tag:"phone390",w:390,h:868},{tag:"phone444",w:444,h:986},
                    {tag:"landscape",w:868,h:390},{tag:"narrow320",w:320,h:720}];
        }
        function test_label_never_overlaps_badge(row) {
            host.width=row.w; host.height=row.h; waitForRendering(host);
            const label=byText(picker,host.longName);
            const badge=byText(picker,"Current") || byText(picker,"Atual");
            verify(label !== null && badge !== null);
            verify(label.width > 0); verify(label.x+label.width+8 <= badge.x, "badge collided with long label");
            verify(label.y >= 0 && label.y+label.height <= label.parent.height, "label clipped vertically");
        }
        function test_scrim_opaque_while_animating() {
            picker.open=false; tryCompare(picker,"visible",false);
            picker.duration=800; picker.open=true; wait(45);
            verify(picker.progress>0 && picker.progress<1);
            compare(grabImage(host).pixel(4,4),Qt.color("#132034"));
            picker.open=false; tryCompare(picker,"visible",false);
        }
    }
}
