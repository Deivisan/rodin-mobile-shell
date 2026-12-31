import QtQuick
import QtTest
Item {
    width: 390; height: 868
    QuickToggle { id: wifi; x: 16; y: 8; width: 100; height: 72; symbol: "W"; label: "Wi-Fi"; stateText: "Indisponível" }
    SignalSpy { id: observed; target: wifi; signalName: "clicked" }
    TestCase {
        name: "RodinShadeTile"; when: windowShown
        function test_state_data() {
            return [{tag:"320px-3cols",w:85,s:"Indisponível"},{tag:"390px-3cols",w:109,s:"Desligado"},
                    {tag:"444px-4cols",w:92,s:"Sem rede"},{tag:"provider",w:85,s:"Conectado"}];
        }
        function test_state(data) {
            wifi.width=data.w; wifi.stateText=data.s; waitForRendering(wifi);
            const state=findChild(wifi,"rodinTileState");
            verify(state.visible); compare(state.text,data.s); verify(state.contentWidth <= state.width);
            compare(wifi.Accessible.name,"Wi-Fi: "+data.s);
            const shot=grabImage(wifi); verify(shot.width===data.w && shot.height===72);
        }
        function test_enabled_only() {
            observed.clear(); wifi.enabled=false; mouseClick(wifi); compare(observed.count,0);
            wifi.enabled=true; mouseClick(wifi); compare(observed.count,1);
        }
    }
}
