import QtQuick
import QtTest
Rectangle {
    id: page; width: 664; height: 370; color: "#111e2e"
    Text { x: 18; y: 12; text: "RODIN  /  GAVETA"; color:"#69c6ed"; font.bold:true; font.letterSpacing:2; font.pixelSize:11 }
    Text { x: 18; y: 38; text: "A última fileira, sem adivinhação"; color:"#f1f5fc"; font.pixelSize:22; font.bold:true }
    Text { x:18; y:75; text:"Qt Quick · área útil 272 px · tela lógica de 320 px com teclado"; color:"#b2c1d5"; font.pixelSize:12 }
    Rectangle { x:12; y:112; width:314; height:204; radius:13; color:"#17283a" }
    Rectangle { x:338; y:112; width:314; height:204; radius:13; color:"#17283a" }
    Text { x:32; y:126; text:"ANTES   /   5 colunas fixas"; color:"#bbc9d9"; font.pixelSize:13; font.bold:true }
    Text { x:358; y:126; text:"AGORA   /   ajuste pela largura"; color:"#83d7ff"; font.pixelSize:13; font.bold:true }
    Before { id: old; x:32; y:158; width:272; height:130 }
    After { id: current; x:358; y:158; width:272; height:130 }
    Text { x:18; y:330; text:"Código da grade do shell · catálogo e ícones de teste · sem DSI/Mali"; color:"#a3b6c9"; font.pixelSize:12 }
    HomeLabel { id: cap; x:0; y:0; visible:false }
    TestCase {
        name: "RodinDrawer"; when: windowShown
        function collect(item) {
            let hits = item.objectName === "fixtureIcon" ? [item] : [];
            for (const child of item.children) hits = hits.concat(collect(child));
            return hits;
        }
        function iconLeft(icon,view) { return icon.mapToItem(view,0,0).x; }
        function overflow(view) {
            let distance = 0;
            for (const icon of collect(view)) {
                const pos=iconLeft(icon,view);
                distance=Math.max(distance, -pos, pos+icon.width-view.width);
            }
            return distance;
        }
        function test_compact_data() {
            return [{tag:"320",w:272,cols:3},{tag:"390",w:342,cols:4},{tag:"444",w:396,cols:5}];
        }
        function test_compact(row) {
            current.width=row.w; wait(15);
            compare(current.report.cols,row.cols);compare(collect(current).length,6);
            verify(overflow(current)<=1,"icon crosses viewport");
        }
        function test_finish_and_affordance() {
            current.width=272; waitForRendering(current);
            const indicator=findChild(current,"indicatorFixture");
            verify(indicator!==null && indicator.visible); verify(current.report.overflow>1);
            current.viewport.contentY=current.report.overflow; wait(20);
            verify(current.viewport.atYEnd);
            const last=collect(current)[5]; const p=last.parent.mapToItem(current,0,last.parent.height);
            verify(p.y<=current.height+1, "last label unreachable");
            current.entries=["Firefox"]; wait(20); verify(!indicator.visible);
            current.entries=["Firefox","Chrome","Ladybird","OpenCode","Telegram","VLC"];
            current.viewport.contentY=0; current.viewport.returnToBounds();
        }
        function test_historical_bounds_and_capture() {
            current.width=272; current.viewport.contentY=0; wait(50);
            compare(old.report.cols,5);verify(overflow(old)>1,"historical crop no longer reproduces");
            verify(overflow(current)<=1);
            grabImage(page).save("drawer-fit.png");
        }
        function test_label_backplate_contrast() {
            cap.visible=true; cap.color="#ffffff"; waitForRendering(cap);
            const photo=grabImage(cap);
            const label=cap.children.find(i=>i.text==="Telegram"), plate=label.children[0];
            const edge=plate.mapToItem(cap,2,plate.height/2);
            const backdrop=photo.pixel(Math.floor(edge.x),Math.floor(edge.y));
            const lin=v=>v<=0.04045?v/12.92:Math.pow((v+0.055)/1.055,2.4);
            const lum=c=>0.2126*lin(c.r)+0.7152*lin(c.g)+0.0722*lin(c.b);
            const origin=plate.mapToItem(cap,0,0); let ink=0;
            // Search within the plate, clear of rounded edges/white wallpaper.
            for(let y=Math.ceil(origin.y+3);y<Math.floor(origin.y+plate.height-3);y++)
                for(let x=Math.ceil(origin.x+6);x<Math.floor(origin.x+plate.width-6);x++)
                    ink=Math.max(ink,lum(photo.pixel(x,y)));
            const contrast=(ink+0.05)/(lum(backdrop)+0.05);
            verify(ink>0.8);verify(contrast>=4.5);
            console.log("Rodin label on white wallpaper, sampled contrast: "+contrast.toFixed(2)+":1");
            cap.visible=false;
        }
    }
}
