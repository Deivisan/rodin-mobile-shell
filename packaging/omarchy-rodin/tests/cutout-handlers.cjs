// Evaluate the prepared QML handler, not a second implementation.
const fs = require("node:fs"), path = require("node:path"), vm = require("node:vm");
const assert = require("node:assert/strict");
const shell = fs.readFileSync(path.join(process.argv[2],"overlay/mobile/shell.qml"),"utf8");
const profile = JSON.parse(shell.match(/readonly property var panelProfile: \((\{[^\n]+\})\)/)[1]);
const scope = {}; vm.createContext(scope);
const start = shell.indexOf("function rodinTopCutout("), end = shell.indexOf("readonly property var topCutout:",start);
assert.ok(start >= 0 && end > start); vm.runInContext(shell.slice(start,end),scope);
const base = {id:0,name:"DSI-1",hardwareDetails:{backend:"drm"},disabled:false,dpmsStatus:true,mirrorOf:"none",
              transform:0,scale:3.13,width:1220,height:2712};
const args = {ids:"xiaomi,rodin",name:"DSI-1",w:390,h:867,layer:390,monitors:[base]};
function cut(extra={}) {
    const {ids,name,w,h,layer,monitors}={...args,...extra};
    const r=scope.rodinTopCutout(ids,name,w,h,layer,monitors,profile); return r===null ? null : Array.from(r);
}
for (const [w,h,scale,rect] of [[1220,2712,1,[571,0,649,102]],[488,1084,2.5,[228,0,260,41]],
                         [406,904,3,[190,0,216,34]],[444,986,2.75,[207,0,237,38]],[390,867,3.13,[182,0,208,33]]]) {
    assert.deepEqual(cut({w,h,layer:w,monitors:[{...base,scale}]}),rect);
}
for (const name of ["Virtual-1","VKMS-1","WAYLAND-1","HDMI-A-1","DP-1","DSI-1-extra",""]) {
    assert.equal(cut({name,monitors:[{...base,name}]}),null,name);
}
for (const ids of ["", "xiaomi,rodin\0", "mediatek,mt6899", "mediatek,mt6899\0","xiaomi,rodin-other\0","vendor,prefix-xiaomi,rodin\0"]) assert.equal(cut({ids}),null);
for (const change of [
    {hardwareDetails:{backend:"wayland"}},{hardwareDetails:{backend:"headless"}},{hardwareDetails:{}},{hardwareDetails:null},
    {name:"DSI-2"},{scale:1},{scale:null},{scale:0},{disabled:true},{dpmsStatus:false},{mirrorOf:"2"},{mirrorOf:null},{id:null},{width:1080,height:2400},
    ...[1,2,3,4,5,6,7,undefined].map(transform=>({transform}))
]) assert.equal(cut({monitors:[{...base,...change}]}),null, JSON.stringify(change));
for (const extra of [{layer:389},{w:320,h:720,layer:320},{w:0,layer:0},{w:390.5,layer:390.5},{h:0},{h:NaN},
                     {monitors:null},{monitors:[]},{monitors:[base,base]},{monitors:[base,null]},
                     {monitors:[base,{name:"HDMI-A-1",disabled:false,mirrorOf:"0"}]},
                     {monitors:[base,{name:"HDMI-A-1",disabled:false}]}]) assert.equal(cut(extra),null,JSON.stringify(extra));
assert.deepEqual(cut({monitors:[base,{id:1,name:"HDMI-A-1",disabled:false,mirrorOf:"none"}]}),[182,0,208,33]);
// Check that a virtual monitor actually removes the margin in both bar wings.
assert.match(shell,/leftEnd: topCutout \? topCutout\[0\] - 8 : Math.floor\(width \/ 2\)/);
assert.match(shell,/rightStart: topCutout \? topCutout\[2\] \+ 8 : Math.floor\(width \/ 2\)/);
assert.match(shell,/implicitHeight: topCutout \? Math.max\(32, topCutout\[3\]\) : 32/);
assert.match(shell,/"hyprctl", "-j", "monitors", "all"/);
assert.match(shell,/epoch !== statusBar.outputEpoch/);
console.log("PASS exact canonical projection + missing/nested/virtual/external/mirrored/clipped/rotated output");
