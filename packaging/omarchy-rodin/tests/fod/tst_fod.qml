import QtQuick
import QtTest
import "."
TestCase {
    id: suite
    name: "RodinFodOverview"
    width:320; height:440
    visible:true
    when:windowShown
    Item {
        id: root
        property string panel: "home"
        width: parent.width; height: parent.height
        SecurityCard { id: card; anchors.fill: parent }
    }
    function labels(item, list) {
        if (item.text !== undefined) list.push(item);
        for (let child of item.children) labels(child,list);
    }
    function test_truthful_when_open_and_closed() {
        root.panel="home"; compare(card.visible,false);
        root.panel="security"; tryCompare(card,"visible",true);
        let list=[];labels(card.contentItem, list);
        compare(list.length,4);
        verify(list.some(item=>item.text==="Indisponível no Arch do Rodin"));
        verify(list.some(item=>item.text.includes("não altera o bloqueio")));
        mouseClick(card,40,72);
        compare(root.panel,"security");
        root.panel="home";tryCompare(card,"visible",false);
    }
    function test_fit_after_navigating() {
        root.panel="security";
        for (const w of [280,320,390,444]) {
            suite.width=w;wait(5);
            let list=[];labels(card.contentItem,list);
            for (const label of list) {
                verify(!label.truncated && label.paintedWidth <= label.width+1);
                let bounds=label.mapToItem(card.contentItem,0,0);
                verify(bounds.x>=0 && bounds.x+label.width<=w+1);
                verify(bounds.y>=0 && bounds.y+label.height<=card.contentHeight+1);
            }
        }
    }
}
