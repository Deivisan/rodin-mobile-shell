// SPDX-License-Identifier: GPL-2.0-or-later
// Invoke the patched native JS methods with temporary, in-memory application
// and folder objects. Does not read/write the user's dconf or application list.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import vm from 'node:vm';

if (!process.argv[2]) throw new Error('usage: node probe-launcher.mjs PATCHED_SHELL_CHECKOUT');
const dir=path.resolve(process.argv[2],'js/ui');
const src=fs.readFileSync(path.join(dir,'appDisplay.js'),'utf8');
const {appAllowed}=await import(pathToFileURL(path.join(dir,'rodinProfile.js')));
const approved=['firefox.desktop','google-chrome.desktop','org.ladybird.Ladybird.desktop',
    'ai.opencode.desktop.dev.desktop','org.telegram.desktop.desktop','vlc.desktop'];
const fixture='rodin-qa-A.desktop',blocked='google-chrome.desktop', favorite='firefox.desktop';
const ids=[...approved,fixture,'qv4l2.desktop'];
const apps = new Map(ids.map(id=>[id,{get_id:()=>id,get_app_info:()=>({get_id:()=>id}),app_info:{get_id:()=>id}}]));
const api={lookup_app:id=>apps.get(id),get_installed:()=>[...apps].map(([,a])=>a.get_app_info())};
const parentCtl={initialized:true,shouldShowApp:i=>i.get_id()!==blocked};
let desktop='GNOME-Rodin:GNOME',wrote=0,state;
const ctx={GLib:{getenv:()=>desktop},Shell:{AppSystem:{get_default:()=>api,search:()=>[[...ids]]},
    AppUsage:{get_default:()=>({compare:()=>0})}},appAllowed,global:{settings:{is_writable:()=>true}},
    _getCategories:()=>['Game'],_listsIntersect:(a,b)=>a.some(x=>b.includes(x)),
    AppIcon:class {constructor(a){this.id=a.get_id();}},FolderIcon:class {
        constructor(id){this.id=id;this.view={getAllItems:()=>state[id].map(id=>({id}))};}
        setMaxIconSize(){} destroy(){}
    }};
const op=src.indexOf('function isRodinDesktop()');
const end=src.indexOf('\n}',op);
assert.ok(op>=0 && end>op);
vm.runInNewContext(src.slice(op,end+2),ctx);
function method(cls,name) {
    const start=src.indexOf('class '+cls+' ');
    assert.ok(start>=0,cls);
    const a=src.indexOf('\n    '+name+'(',start),b=src.indexOf('\n    }',a);
    assert.ok(a>start && b>a,name);
    return vm.runInNewContext('({'+src.slice(a,b+6)+'})',ctx)[name];
}
const folder=method('FolderView','_loadApps'),grid=method('AppDisplay','_loadApps'),
    search=method('AppSearchProvider','getInitialResultSet'),ensure=method('AppDisplay','_ensureDefaultFolders');
const favorites={isFavorite:id=>id===favorite};
function folderIDs(explicit, excluded=[], categories=[]) {
    const f={_folder:{get_strv:k=>({'excluded-apps':excluded,apps:explicit,categories}[k])},
        _parentView:{getAppInfos:()=>api.get_installed()},_items:new Map(),
        _parentalControlsManager:parentCtl,_appFavorites:favorites};
    return Array.from(folder.call(f),i=>i.id);
}
const settings={get_user_value:()=>null,get_strv:()=>['single','empty','pair'],path:'/fixture/',
    set_strv:()=>{wrote++;}};
const g={_folderSettings:settings,_parentalControlsManager:parentCtl,_appFavorites:favorites,
    _items:new Map(),_grid:{layout_manager:{iconSize:32}},deleteFolder:()=>{wrote++;}};
const sp={_appSys:api,_parentalControlsManager:parentCtl,_systemActions:{getMatchingActions:()=>['lock-screen']}};
assert.deepEqual(folderIDs([favorite,fixture,blocked,favorite,'missing.desktop']),[favorite]);
assert.ok(!folderIDs([],[],['Game']).includes(fixture));
assert.deepEqual(folderIDs([favorite],[favorite]),[]);
state={single:folderIDs([favorite,fixture]),empty:folderIDs([fixture]),pair:folderIDs(approved.slice(-2))};
const icons=Array.from(grid.call(g),i=>i.id);
assert.ok(icons.includes('pair') && icons.includes(favorite) && !icons.includes(blocked) && !icons.includes(fixture));
assert.equal(icons.length,4); // 5 eligible apps, two in one folder => four icons
ensure.call(g);assert.equal(wrote,0,'curating a grid must not change stored folders');
const res=Array.from(await search.call(sp,['a'],null));
assert.deepEqual(res,[...approved.filter(id=>id!==blocked),'lock-screen']);
desktop='GNOME';
assert.ok(folderIDs([fixture,favorite]).includes(fixture) && !folderIDs([favorite]).length);
const stock=Array.from(await search.call(sp,['a'],null));
assert.ok(stock.includes(fixture) && stock.includes('lock-screen') && !stock.includes(blocked));
grid.call(g);assert.equal(wrote,2,'stock upstream behavior retained');
console.log('PASS: root grid, folder IDs/categories, lone/empty/pair, search, parental filter, actions & stock GNOME');

// Also exercise the actual upstream workspace-box allocator, not a CSS mock.
const ws=fs.readFileSync(path.join(dir,'workspacesView.js'),'utf8');
const a=ws.indexOf('\n    _getFirstFitSingleWorkspaceBox('),b=ws.indexOf('\n    }',a);
assert.ok(a>=0 && b>a);
class Box {constructor({x1=0,y1=0}={}){this.x1=x1;this.y1=y1;}
    get_origin(){return [this.x1,this.y1];} get_size(){return [this.w,this.h];}
    set_size(w,h){this.w=w;this.h=h;}}
const wm={GLib:ctx.GLib,Clutter:{ActorBox:Box,TextDirection:{RTL:1}},
    Main:{layoutManager:{size_class:0,primaryIndex:0}},SizeClass:{XSMALL:0},
    OverviewControls:{ControlsState:{WINDOW_PICKER:1,APP_GRID:2}},
    Math:{clamp:(n,a,b)=>Math.min(b,Math.max(a,n))},Util:{lerp:(a,b,n)=>a+(b-a)*n}};
const alloc=vm.runInNewContext('({'+ws.slice(a,b+6)+'})._getFirstFitSingleWorkspaceBox',wm);
const viewport=new Box();viewport.set_size(450,200);
function first({n=4,active=2,rtl=0,state=2,screen=0}={}) {
    const previews=Array.from({length:n},()=>({get_preferred_width:()=>[90,90]}));
    return alloc.call({_workspaces:previews,_monitorIndex:screen,text_direction:rtl,
        _scrollAdjustment:{value:active,upper:n},_overviewAdjustment:{value:state}},viewport,12,false).x1;
}
desktop='GNOME-Rodin:GNOME';
assert.equal(first(),27);assert.equal(first({active:0,rtl:1}),27);
assert.equal(first({state:1}),-24);assert.equal(first({state:1.5}),1.5);
assert.equal(first({n:6}),-24);assert.equal(first({screen:1}),-24);
desktop='GNOME';assert.equal(first(),-24);
console.log('PASS: entire 4-preview strip fits at 450 wide; no size reduction; RTL/transition/long strip/desktop/secondary');
