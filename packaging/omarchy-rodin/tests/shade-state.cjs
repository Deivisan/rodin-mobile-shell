const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const path=process.argv[2]+"/overlay/mobile/";
const q=fs.readFileSync(path+"NotificationShade.qml","utf8"), st=fs.readFileSync(path+"MobileStatus.qml","utf8");
const theme=fs.readFileSync(path+"MobileTheme.qml","utf8");
const fn=(name,source=q)=>source.match(new RegExp("    function "+name+"\\([\\s\\S]*?\\n    \\}"))[0];
const scope={};vm.createContext(scope);for(const n of ["radioState","brightnessReading"])vm.runInContext(fn(n,n==="brightnessReading"?theme:q),scope);
for (const [w,value] of [[null,"Indisponível"],[{},"Indisponível"],[{available:false,radio:false},"Indisponível"],
 [{available:true,radio:false,connected:true},"Desligado"],[{available:true,radio:true,connected:false},"Sem rede"],
 [{available:true,radio:true},"Ligado"],[{available:true,radio:true,connected:true},"Conectado"]]) assert.equal(scope.radioState(w),value);
const good={schema:"org.rodin.host-capabilities/1",scope:"host-readonly",view:"snapshot",allows_actions:false,epoch:"A",
capabilities:{"display.brightness_read":{state:"measured",visible:true,source:"leds:lcd-backlight/brightness,max_brightness",unit:"%",value:0}}};
function level(r,x){const h=JSON.parse(JSON.stringify(good));Object.assign(h,r); Object.assign(h.capabilities["display.brightness_read"],x);return scope.brightnessReading(h)}
assert.equal(level(),0);assert.equal(level({}, {value:42.2}),42.2);
for(const row of [{visible:false},{value:NaN},{value:"0"},{value:101},{source:"pixel"},{unit:"nits"},{state:"unavailable"}])assert.equal(level({},row),-1);
for(const change of [{epoch:""},{schema:"other"},{allows_actions:true},{scope:"fixture"},{view:"cards"}])assert.equal(level(change),-1);
assert.doesNotMatch(fn("showDetail"),/networkAction\("scan"/);
assert.match(q,/onClicked: shade.showDetail\("wifi"\)/);assert.equal((q.match(/onClicked: shade.showDetail\("wifi"\)/g)||[]).length,1);
assert.doesNotMatch(q,/id: brightnessThrottle|MobileStatus\.brightness\(/);
assert.doesNotMatch(st,/Component.onCompleted: control\(\["restore"\]\)|"auto-run"\]\s*$/m);
console.log("PASS: Wi-Fi semantics, read-only LED evidence and a single network tile");
