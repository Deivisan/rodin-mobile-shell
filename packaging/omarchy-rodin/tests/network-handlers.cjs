// Exercise the JS handlers from the assembled QML, not rewrites of them.
// No compositor/IPC/hardware: all side effects are observable test doubles.
const {readFileSync} = require("node:fs");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const file = name => readFileSync(process.argv[2] + "/" + name, "utf8");
function source(text, name) {
    const start = text.indexOf("    function " + name + "(");
    assert.notEqual(start, -1, name);
    // Only these known pinned handlers are extracted; they do not contain braces in strings.
    let first = text.indexOf("{", start), i = first, depth = 1;
    while (depth && ++i < text.length) depth += (text[i] === "{") - (text[i] === "}");
    assert.equal(depth, 0);
    return text.slice(start, i + 1);
}
const settings = file("settings/shell.qml"), shade = file("NotificationShade.qml");
const calls = [];
const scope = {speedOpen: false, dnsEditing: false,
    net: {run: cmd => calls.push("wifi:" + cmd)}, wifiDeviceRun: () => calls.push("adapter"),
    opening: () => {}, motion: {begin: () => {}, animateTo: () => {}},
    fetchWeather: a => calls.push("weather:" + a), MobileStatus: {refresh: () => calls.push("refresh")}};
let panel = "home";
Object.defineProperty(scope, "panel", {get: () => panel, set: next => {
    panel = next; scope.panelOpened(); // model Connections.onPanelChanged in Settings
}});
vm.createContext(scope);
for (const n of ["rodinPanel", "panelOpened", "openPanel"]) vm.runInContext(source(settings, n), scope);
assert.match(settings, /function onPanelChanged\(\) \{ root\.panelOpened\(\); \}/);
for (const n of ["begin", "open"]) vm.runInContext(source(shade, n), scope);
scope.openPanel("data"); // former modem deeplink
assert.equal(panel, "network"); assert.deepEqual(calls.splice(0), ["wifi:status"]);
scope.openPanel("network"); assert.deepEqual(calls.splice(0), ["wifi:status"]);
scope.openPanel("wifi"); assert.deepEqual(calls.splice(0), ["wifi:status", "adapter"]);
scope.begin(); scope.open(); assert.deepEqual(calls, ["refresh", "refresh", "weather:status"]);
// No commands or network connections: execute the exact predicates/state reducer from the artifact.
for (const n of ["wifiAllows","updateWifi"]) vm.runInContext(source(settings, n), scope);
Object.assign(scope, {wifi: {available:false}, ipAuto:true, dnsAuto:true, networks:[]});
const connected = {available:true,radio:true,interface:"wlan0",connected:true,uuid:"A"};
for (const bad of [null,{}, {available:false}, {...connected,radio:false}, {...connected,interface:""}]) {
    assert.equal(scope.wifiAllows(bad,"status"),true);
    for (const op of ["scan","connect","speed","disconnect","ipv4","dns","forget"])
        assert.equal(scope.wifiAllows(bad,op),false,op);
}
const unassociated = {...connected,connected:false,uuid:""};
assert.equal(scope.wifiAllows(unassociated,"scan"),true);  // allowed to discover a network
assert.equal(scope.wifiAllows(unassociated,"speed"),false);
assert.equal(scope.wifiAllows(unassociated,"disconnect"),false);
assert.equal(scope.wifiAllows(connected,"ipv4",{uuid:"A"}),true);
assert.equal(scope.wifiAllows(connected,"ipv4",{uuid:"old"}),false);
assert.equal(scope.wifiAllows(connected,"scan",{interface:"old"}),false);
assert.equal(scope.wifiAllows(connected,"surprise"),false);
scope.updateWifi(connected); scope.speedOpen = true; scope.networks = ["stale"]; scope.ipEditing = "gateway";
scope.updateWifi(null); assert.equal(scope.speedOpen,false); assert.equal(scope.networks.length,0);
assert.equal(scope.ipEditing,""); assert.equal(scope.wifi.available,false);
assert.match(settings, /if \(running \|\| !root\.wifiAllows\(root\.wifi, action, values\)\) return/);
assert.match(settings, /label: "Speed test"; enabled: root\.wifiAllows\(root\.wifi, "speed"\)/);
assert.match(settings, /label: "Disconnect"; enabled: root\.wifiAllows\(root\.wifi, "disconnect"\)/);
