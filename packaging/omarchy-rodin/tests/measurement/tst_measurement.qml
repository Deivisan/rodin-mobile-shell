import QtQuick
import QtTest
import "."
TestCase {
    width: 390; height: 600; visible: true; when: windowShown
    name: "RodinSessionMeasurement"
    SpeedTestView { id: view; width: 320; anchors.centerIn: parent }
    function texts(item, found) {
        if (item.text !== undefined) found.push(item.text);
        for (const child of item.children) texts(child, found);
    }
    function init() {
        view.linkReady = false; view.linkKey = "";
        view.cancelRun(); view.fixtureFinish(0);
    }
    function test_idle_and_no_link() {
        let found=[];texts(view,found);
        verify(found.includes("Wi-Fi não conectado nesta sessão."));
        compare(found.filter(t=>t==="—").length,3);
        view.start();compare(view.running,false);
        view.linkReady=true;view.linkKey="A";
        verify(!view.running);
        found=[];texts(view,found);verify(found.some(t=>t.includes("25 MiB")));
    }
    function test_zero_is_not_missing() {
        view.linkReady=true;view.linkKey="A";view.start();
        verify(view.running);
        view.ingest('{"phase":"done","ping_ms":0,"download_mbps":0,"upload_mbps":0}');
        view.fixtureFinish(0);verify(view.finished);
        let found=[];texts(view,found);
        verify(found.includes("0"));compare(found.filter(t=>t==="0.0").length,2);
        verify(found.includes("Medição HTTP concluída · Cloudflare."));
    }
    function test_partial_is_not_complete() {
        view.linkReady=true;view.start();
        view.ingest('{"phase":"download","mbps":8}');
        compare(view.downMbps,8);
        view.ingest('{"phase":"done","ping_ms":9,"download_mbps":8}');
        view.fixtureFinish(0);verify(!view.finished);compare(view.downMbps,-1);
        compare(view.message,"Amostra incompleta.");
    }
    function test_error_exit_is_not_pass() {
        view.linkReady=true;view.start();
        view.ingest('{"phase":"done","ping_ms":1,"download_mbps":2,"upload_mbps":3}');
        view.fixtureFinish(1);verify(!view.finished);compare(view.pingMs,-1);
    }
    function test_link_change_invalidates_and_late_rows_ignored() {
        view.linkReady=true;view.linkKey="A";view.start();
        view.ingest('{"phase":"ping","ms":21}');
        view.linkKey="B";verify(!view.collecting);compare(view.pingMs,-1);
        view.ingest('{"phase":"done","ping_ms":1,"download_mbps":2,"upload_mbps":3}');
        view.fixtureFinish(0);verify(!view.finished);compare(view.pingMs,-1);
    }
}
