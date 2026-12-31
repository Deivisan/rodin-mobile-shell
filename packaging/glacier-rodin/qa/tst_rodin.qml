import QtQuick
import QtTest
import "RodinPanel.js" as Panel
TestCase {
    name: "GlacierRodinPanel"
    function test_portraitNative() {
        const m=Panel.metrics("DSI-1","DSI-1",1220,2712,0)
        verify(m.active); compare(m.height,102); compare(m.left,571); compare(m.right,649)
        verify(!Panel.blocksTopPress(m,570,10)); verify(Panel.blocksTopPress(m,571,10))
        verify(!Panel.blocksTopPress(m,649,90)); verify(!Panel.blocksTopPress(m,610,102))
    }
    function test_fractional() {
        for (const dims of [[390,868], [391,868], [407,904], [488,1085]]) {
            const m=Panel.metrics("DSI-1","DSI-1",dims[0],dims[1],0)
            verify(m.active)
            verify(m.left <= 571*dims[0]/1220)
            verify(m.right >= 649*dims[0]/1220)
            verify(m.height >= 102*dims[1]/2712)
        }
    }
    function test_nonTargets() {
        for (const v of [["HDMI-A-1","HDMI-A-1",390,868,0],["HEADLESS-1","DSI-1",390,868,0],
             ["DSI-1","",390,868,0],["DSI-1","DSI-1",450,1000,180],
             ["DSI-1","DSI-1",868,390,90],["DSI-1","DSI-1",390,868,-1],
             ["DSI-1","DSI-1",1000,1000,0]]) {
            const m=Panel.metrics.apply(null,v)
            verify(!m.active)
            compare(m.height,Math.round(Math.min(v[2],v[3])*.07))
            verify(!Panel.blocksTopPress(m,200,8))
        }
    }
}
