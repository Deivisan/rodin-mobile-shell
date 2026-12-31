// SPDX-License-Identifier: GPL-2.0-or-later
// Run against a disposable upstream checkout AFTER apply.sh. Exec the actual
// shipped panel methods with actors recording the boxes, not an alternate allocator.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import vm from 'node:vm';

if (!process.argv[2])
    throw new Error('usage: node probe-panel.mjs PATH/TO/PATCHED/gnome-shell-mobile');
const dir = path.resolve(process.argv[2], 'js/ui');
const panelFile = await readFile(path.join(dir, 'panel.js'), 'utf8');
const panelClass = panelFile.indexOf('export class Panel extends St.Widget');
assert.ok(panelClass >= 0);
const src = panelFile.slice(panelClass);
const main = await readFile(path.join(dir, 'main.js'), 'utf8');
const {cutoutBoxes, fromDisplayConfig, safePanel} = await import(
    pathToFileURL(path.join(dir, 'rodinProfile.js')));
const method = (name, next) => {
    const start = src.indexOf('\n    ' + name + '(');
    const end = src.indexOf('\n    }', start) + 6;
    assert.ok(start >= 0 && end > start && src.indexOf('\n    ' + next + '(', end) > end, name);
    return src.slice(start, end);
};
const spec = ['DSI-1', 'vendor', 'product', ''];
const asVariant = v => ({deepUnpack: () => v});
const state = (scale, m = {}, group = {}, extra = [], props = {}) => {
    const makeMode = () => ['panel',1220,2712,60,3,[2.5,2.75,3,3.125],{'is-current':asVariant(true)}];
    const logical = [0,0,scale,0,true,[spec],{}];
    Object.assign(logical,group);
    const monitors = [[spec,[makeMode()],{'is-builtin':asVariant(true)}]];
    Object.assign(monitors[0], m);
    return fromDisplayConfig(monitors,[logical,...extra],props);
};
assert.equal(state(3,{}, {}, [[451,0,1,0,false,[['DP-1','other','display','']],{}]]), null);
assert.equal(state(3,{}, {}, [], {'layout-mode':asVariant(2)}), null);
assert.equal(state(3,{0:['DSI-1','not the same','product','']}), null);
assert.equal(state(3,{}, {5:[spec,spec]}), null);
assert.equal(state(3,{1:[]}), null);
const cpu = {cutoutBoxes,safePanel,Clutter:{TextDirection:{RTL:1},ActorBox:class {}},
    Main:{layoutManager:{size_class:0,primaryMonitor:null}},SizeClass:{XSMALL:0}};
const methods = vm.runInNewContext('({' + method('vfunc_allocate','_allocatePhoneBoxes') + ',' +
    method('_allocatePhoneBoxes','_onWindowDragGestureRecognize') + ',' +
    method('_rodinInset','vfunc_get_preferred_height') + '})', cpu);
const newActor = width => ({
    get_preferred_width: () => [width,width],
    allocate(box) { this.range = [box.x1,box.x2]; },
});
function draw(scale,widths,rtl,env={},stageWidth) {
    const w=Math.round(1220/scale), h=Math.round(2712/scale);
    cpu.Main.layoutManager.primaryMonitor = {width:w,height:h};
    cpu.Main.layoutManager.size_class = env.sizeClass ?? 0;
    cpu.Main.layoutManager.findMonitorForActor = () => null;
    const actor = {...methods,_rodinDisplay:'display' in env ? env.display : state(scale),
        get_text_direction:()=>Number(rtl),set_allocation:()=>{},
        _leftBox:newActor(widths[0]),_centerBox:newActor(widths[1]),_rightBox:newActor(widths[2])};
    actor.vfunc_allocate({x1:0,y1:0,x2:stageWidth ?? w,y2:Math.ceil(102/scale)});
    return [actor._leftBox,actor._centerBox,actor._rightBox];
}
let cases = 0;
for (const scale of [2,2.5,2.75,3,3.125,4]) {
    const w=Math.round(1220/scale),h=Math.round(2712/scale);
    const {left,right,height}=safePanel(state(scale),w,h);
    assert.ok(left*scale <= 571 && right*scale >= 649 && height*scale >= 102);
    for (const rtl of [true,false]) for (const sizeClass of [0,1]) {
        for (const widths of [[96,40,120],[0,25,190],[240,50,10],[340,12,356],
            [200,1000,2],[0,1000,0],[87,0,140],[w,w,w],[0,0,0]]) {
            const boxes=draw(scale,widths,rtl,{sizeClass});
            for (const {range:[lo,hi],clip_to_allocation:clip} of boxes) {
                assert.ok(clip && lo>=0 && hi>=lo && hi<=w, 'unclipped/outside '+[scale,lo,hi]);
                assert.ok(hi===lo || hi<=left || lo>=right, 'camera collision '+[scale,lo,hi,left,right]);
            }
            const visible=boxes.map(a=>a.range).filter(([a,b])=>a<b).sort(([a],[b])=>a-b);
            assert.ok(visible.every(([lo],i)=>!i || visible[i-1][1]<=lo), 'boxes overlap');
            cases++;
        }
    }
}
const fallback = draw(3.125,[80,30,90],false,{display:null});
assert.deepEqual(fallback[1].range,[180,210]); // stock upstream center on virtual monitor
assert.equal(fallback[0].clip_to_allocation,false);
assert.equal(draw(3.125,[80,30,90],false,{},450)[0].clip_to_allocation,false); // hotplug
// Exercise the actual stylesheet selection, including the original greeter / HC branch.
const selectStart=main.indexOf('export function getStyleVariant()');
const selectEnd=main.indexOf('\nfunction _loadDefaultStylesheet()',selectStart);
assert.ok(selectStart>=0 && selectEnd>selectStart);
const settings={colorScheme:0,high_contrast:false};
const ctx={St:{Settings:{get:()=>settings},SystemColorScheme:{PREFER_DARK:1,PREFER_LIGHT:2}},
    GLib:{getenv:()=>'GNOME-Rodin:GNOME'},sessionMode:{currentMode:'user',
        colorScheme:'prefer-dark',stylesheetName:'gnome-shell.css'},_getStylesheet:n=>n};
const sheet=vm.runInNewContext(main.slice(selectStart,selectEnd).replace('export function','function')+
    '\n_getDefaultStylesheet',ctx);
assert.equal(sheet(),'gnome-shell-light.css');
settings.colorScheme=1;
assert.equal(sheet(),'gnome-shell-dark.css');
settings.high_contrast=true;
assert.equal(sheet(),'gnome-shell-high-contrast.css');
ctx.sessionMode.currentMode='gdm';
settings.high_contrast=false;
settings.colorScheme=0;
assert.equal(sheet(),'gnome-shell-dark.css');
console.log(cases+' real allocator cases; DSI/mirror/hotplug, native theme selection OK (actor harness, not DSI)');
