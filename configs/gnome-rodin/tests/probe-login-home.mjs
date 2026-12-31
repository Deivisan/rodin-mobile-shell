// SPDX-License-Identifier: GPL-2.0-or-later
// Exercise the actual pinned GNOME controls and opacity methods. No D-Bus,
// keyboard, GSettings or network connection; no graphical/physical claims.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';

const dir=process.argv[2];
if (!dir) throw new Error('usage: node probe-login-home.mjs CHECKOUT [--baseline]');
const baseline=process.argv[3]==='--baseline';
const text=fs.readFileSync(path.join(dir,'js/ui/overviewControls.js'),'utf8');
const state={HIDDEN:0,WINDOW_PICKER:1,APP_GRID:2},mode={};
let desktop,windows,queries;
const main={layoutManager:{primaryMonitor:{y:0},monitors:[{}]},sessionMode:mode};
const ctx={ControlsState:state,SizeClass:{XSMALL:0},Main:main,
    Meta:{TabList:{NORMAL_ALL:7}},GLib:{getenv:key=>{
        assert.equal(key,'XDG_CURRENT_DESKTOP');return desktop;}},
    global:{display:{get_tab_list:(kind,space)=>{
        assert.equal(kind,7);assert.equal(space,null);queries++;return windows;}}},
    Overview:{ANIMATION_TIME:250},Clutter:{AnimationMode:{EASE_OUT_QUAD:1}},
    STARTUP_ANIMATION_TIME:250,Math:{round:Math.round,clamp:(n,lo,hi)=>Math.max(lo,Math.min(hi,n))}};
function method(name,async=false){
    const i=text.indexOf('\n    '+(async?'async ':'')+name+'(');
    const j=text.indexOf('\n    }',i);
    assert.ok(i>=0 && j>i,name);
    return vm.runInNewContext('({'+text.slice(i,j+6)+'})',ctx)[name];
}
const animate=method('runStartupAnimation',true),getOpacity=method('_getAppDisplayOpacity');
async function probe({env='GNOME-Rodin:GNOME',size=0,outputs=1,
        current='user',locked=false,greeter=false,overview=true,list=[]}={}) {
    desktop=env;windows=list;queries=0;
    Object.assign(mode,{currentMode:current,isLocked:locked,isGreeter:greeter,hasOverview:overview});
    Object.assign(main.layoutManager,{size_class:size,monitors:Array(outputs).fill({})});
    const ease=async()=>{};
    const controls={prepareToEnterOverview(){},easeAsync:ease,
        layout_manager:{ensureAllocation:ease},
        _searchEntryBin:{height:20,easeAsync:ease,get_transformed_position:()=>[0,0]},
        _searchController:{searchActive:false},
        dash:{height:100,margin_bottom:20,showAppsButton:{},easeAsync:ease},
        _stateAdjustment:{value:-1,async easeAsync(n){assert.equal(this.value,0);this.value=n;}}};
    await animate.call(controls);
    assert.equal(controls._ignoreShowAppsButtonToggle,false);
    return [controls._stateAdjustment.value,controls.dash.showAppsButton.checked,getOpacity.call(controls),queries];
}
if (baseline) {
    assert.deepEqual(await probe(),[1,false,0,0]);
    console.log('BASELINE: fresh phone startup chose window picker; app grid opacity = 0');
} else {
    assert.deepEqual(await probe(),[2,true,255,1]);
    assert.deepEqual(await probe({list:[{skip_taskbar:true}]}),[2,true,255,1]);
    assert.deepEqual(await probe({list:[{skip_taskbar:false}]}),[1,false,0,1]);
    assert.deepEqual(await probe({size:1}),[1,false,255,0]);
    for (const options of [{env:'GNOME'},{env:'FooGNOME-Rodin'},{env:null},{outputs:2},{outputs:0},
        {current:'gdm',greeter:true},{current:'unlock-dialog',locked:true},
        {greeter:true},{locked:true},{overview:false}])
        assert.deepEqual(await probe(options),[1,false,0,0]);
    console.log('PASS: empty Rodin phone = native app grid at opacity 255; restored window, docked, stock, GDM, lock retain upstream behavior');
}
