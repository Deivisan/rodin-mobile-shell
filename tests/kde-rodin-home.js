/* Node harness for actual pinned layout.js + private first-use overlay.
 * The scripting API is modeled; does not claim a running Plasma/Wayland session.
 */
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const [layoutPath, dockJson, pageJson, servicesJson] = process.argv.slice(2);
const layout = fs.readFileSync(layoutPath,'utf8');
const dock=JSON.parse(dockJson), page=JSON.parse(pageJson);
const ids=[...dock,...page];
const services=servicesJson?JSON.parse(servicesJson):ids;
function run({home='/home/lab',marker=true,seed=true,outputs=1,type='org.kde.plasma.mobile.homescreen.folio',legacy={},folio={},gone=[],configPage=pageJson}={}) {
    const groups={root:{...legacy},Folio:{...folio}};
    let current=['initial'];
    const desktop={
        type,
        get currentConfigGroup(){return current;},
        set currentConfigGroup(v){current=Array.from(v);},
        get configKeys(){return Object.keys(groups[current.join('/')||'root']||{});},
        writeConfig(k,v){let name=current.join('/')||'root';groups[name]??={};groups[name][k]=v;},
    };
    const panels=[];
    const context={
        loadTemplate:t=>panels.push(t), currentActivity:()=>1,
        desktopsForActivity:()=>Array(outputs).fill(desktop),
        fileExists:p=>p==='/lab-profile-config/kde-rodin-folio-home.enabled'?marker:p==='/home/lab/.config/rodin-folio-home.ini'?seed:ids.some(id=>p==='/usr/share/applications/'+id&&!gone.includes(id)),
        userDataPath:()=>home,
        ConfigFile:function(){this.readEntry=k=>k==='dock'?dockJson:configPage;},
        applicationExists:id=>services.includes(id)&&!gone.includes(id),
        applicationPath:()=>'', // reproduce the absolute-entryPath upstream failure
        print:()=>{}
    };
    vm.runInNewContext(layout,context);
    assert.deepEqual(panels,['org.kde.plasma.mobile.defaultNavigationPanel','org.kde.plasma.mobile.defaultStatusBar']);
    assert.equal(desktop.wallpaperPlugin,'org.kde.image');
    assert.deepEqual(current,['Shortcuts']); // existing template shortcut group restored
    return groups;
}
const good=run();
assert.deepEqual(JSON.parse(good.Folio.favorites).map(v=>v.storageId),dock);
assert.deepEqual(JSON.parse(good.Folio.pages)[0].map(v=>v.storageId),page);
assert.ok(JSON.parse(good.Folio.pages)[0].every(e=>e.row>=2&&e.row<=3&&e.column>=0&&e.column<=3&&e.type==='application'));
for(const opt of [{home:'/home/user'},{marker:false},{seed:false},{outputs:2},{type:'org.kde.desktop'},{legacy:{Favourites:'[]'}},{folio:{favorites:'[]'}},{folio:{pages:'[[]]'}},{folio:{homeScreenRows:'3'}},{configPage:'not JSON'}]) {
    const r=run(opt);
    assert.deepEqual(r.Folio,opt.folio||{});
}
const missing=run({gone:[...ids]});
assert.deepEqual(missing.Folio,{});
const stale=run({gone:[dock[0],page[0]]});
assert.equal(JSON.parse(stale.Folio.favorites).length,dock.length-1);
assert.equal(JSON.parse(stale.Folio.pages)[0].length,page.length-1);
assert.ok(!JSON.parse(stale.Folio.pages)[0].some(v=>v.storageId===page[0]));
console.log('PASS exact script: panels/wallpaper/shortcut unchanged, real IDs filtered, valid first-use layout, missing/legacy/empty/custom/multiple/other profile refusal, stale apps skipped. No Plasma runtime.');
