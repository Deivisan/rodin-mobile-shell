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
