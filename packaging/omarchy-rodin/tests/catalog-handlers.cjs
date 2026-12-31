// Host-only: evaluate the prepared shell's own launcher predicates with DesktopEntry-shaped records.
const fs = require("node:fs"), path = require("node:path"), vm = require("node:vm");
const assert = require("node:assert/strict");
const profile=process.argv[2], source=fs.readFileSync(path.join(profile,"overlay/mobile/shell.qml"),"utf8");
const home=fs.readFileSync(path.join(profile,"overlay/mobile/HomeScreen.qml"),"utf8");
const groups=JSON.parse(source.match(/^    readonly property var rodinApps: (.+)$/m)[1]);
const names=JSON.parse(fs.readFileSync(path.join(profile,"daily.json"),"utf8"));
assert.deepEqual(groups,names.map(g=>g.map(n=>n.slice(0,-".desktop".length))));
const start=source.indexOf("    function rodinEntries("), end=source.indexOf("    property var apps:",start);
assert.ok(start>=0 && end>start); const scope={}; vm.createContext(scope);
vm.runInContext(source.slice(start,end),scope);
const fake=(id,extra={})=>({id,execString:"example",name:id,noDisplay:false,...extra});
const selected=scope.rodinEntries([
  fake("Firefox"),fake("vlc.desktop"),fake("org.telegram"),fake("ai.opencode.desktop.dev.desktop"),
  fake("calculator"),fake("org.kde.kcalc"),fake("vlc-copy"),fake("org.ladybird.ladybird"),
  fake("firefox",{noDisplay:true}),fake("firefox-esr"),fake("org.mozilla.firefox",{execString:" "}),
  fake("org.videolan.VLC"),fake("vlc"),fake("org.ladybird.Ladybird"),fake("org.telegram.desktop"),
  fake("ai.opencode.desktop.dev",{execString:undefined,command:["open-code"]})
],groups);
const ids = Array.from(selected,x=>x.id);
assert.deepEqual(ids,["firefox-esr","org.ladybird.Ladybird","ai.opencode.desktop.dev","org.telegram.desktop","vlc"]);
scope.apps=selected;
const binding=source.match(/readonly property var shownApps: \{([\s\S]*?)\n    \}/)[1];
function search(term){scope.appQuery=term;return Array.from(vm.runInContext("(function(){"+binding+"})()",scope),x=>x.id);}
assert.deepEqual(search(""),ids);assert.deepEqual(search("calculator"),[]);assert.deepEqual(search("TELEGRAM"),["org.telegram.desktop"]);
const lookup=home.match(/    function entryFor\(appId\) \{[\s\S]*?\n    \}/)[0];vm.runInContext(lookup,scope);
assert.equal(scope.entryFor("vlc").id,"vlc");assert.equal(scope.entryFor("vlc.desktop"),null);
