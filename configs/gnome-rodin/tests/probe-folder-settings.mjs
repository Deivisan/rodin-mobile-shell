// SPDX-License-Identifier: GPL-2.0-or-later
// Actual Shell projection/removal/layout methods backed by real GSettings,
// with an isolated keyfile backend; no user's dconf or session is touched.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import vm from 'node:vm';
import {pathToFileURL} from 'node:url';

const dir=path.resolve(process.argv[2],'js/ui');
const src=fs.readFileSync(path.join(dir,'appDisplay.js'),'utf8');
const {appAllowed}=await import(pathToFileURL(path.join(dir,'rodinProfile.js')));
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'gnome-rodin-folder-'));
const env={...process.env,XDG_CONFIG_HOME:tmp,GSETTINGS_BACKEND:'keyfile'};
delete env.GSETTINGS_SCHEMA_DIR;
const first='firefox.desktop',second='google-chrome.desktop',third='vlc.desktop',
    fourth='org.ladybird.Ladybird.desktop',hidden='org.example.HiddenDesktopApp.desktop';
const ids=[first,second,third,fourth,hidden];
const apps=new Map(ids.map(id=>[id,{get_id:()=>id,get_app_info:()=>({get_id:()=>id})}]));
const api={lookup_app:id=>apps.get(id),get_installed:()=>[...apps].map(([,a])=>a.get_app_info())};
let desktop='GNOME-Rodin:GNOME',writes=0,emits=0;
const ctx={GLib:{getenv:()=>desktop},Shell:{AppSystem:{get_default:()=>api}},
    appAllowed,global:{settings:{is_writable:()=>true}},_getCategories:()=>[],
    _listsIntersect:()=>false,AppIcon:class{constructor(app){this.id=app.get_id();}}};
const isRodin=src.indexOf('function isRodinDesktop()');
vm.runInNewContext(src.slice(isRodin,src.indexOf('\n}',isRodin)+2),ctx);
function method(cls,name) {
    const clsStart=src.indexOf('class '+cls+' extends ');
    const start=src.indexOf('\n    '+name+'(',clsStart),end=src.indexOf('\n    }',start);
    assert.ok(clsStart>=0 && start>clsStart && end>start,cls+'.'+name);
    return vm.runInNewContext('({'+src.slice(start,end+6)+'})',ctx)[name];
}
const loadFolder=method('FolderView','_loadApps'),remove=method('BaseAppView','removeItemById'),
    save=method('FolderView','_saveCurrentLayout'),loadGrid=method('AppDisplay','_loadApps');
function command(...args) {
    return execFileSync('gsettings',args,{env,encoding:'utf8'}).trim();
}
function schema(id) {
    return 'org.gnome.desktop.app-folders.folder:/org/gnome/desktop/app-folders/folders/'+id+'/';
}
function set(id,key,values) {
    // Test data contains only safe desktop IDs; quoting remains an argv value.
    command('set',schema(id),key,JSON.stringify(values));
}
function get(id,key) {
    const value=command('get',schema(id),key);
    return JSON.parse(value.replace(/^@as /,'').replaceAll("'",'"'));
}
function snapshot() {
    return fs.readFileSync(path.join(tmp,'glib-2.0/settings/keyfile'),'utf8');
}
const parentCtl={shouldShowApp:()=>true},favorites={isFavorite:()=>false};
ctx.FolderIcon=class {
    constructor(id,_path,parent) {
        this.id=id;
        const view={_folder:{get_strv:key=>get(id,key),set_strv:(key,values)=>{writes++;set(id,key,Array.from(values));}},
            _parentView:parent,_items:new Map(),_parentalControlsManager:parentCtl,_appFavorites:favorites,
            _removeItem(item){this._orderedItems.splice(this._orderedItems.indexOf(item),1);},
            _saveCurrentLayout:save,removeItemById:remove,emit(signal){assert.equal(signal,'view-loaded');emits++;}};
        view._orderedItems=Array.from(loadFolder.call(view));
        view.getAllItems=()=>view._orderedItems;
        this.view=view;
    }
    setMaxIconSize(){} destroy(){}
};
function grid() {
    return {_folderSettings:{get_strv:()=>['one','two'],path:'/fixture/'},_parentalControlsManager:parentCtl,
        _appFavorites:favorites,_items:new Map(),_grid:{layout_manager:{iconSize:32}},
        getAppInfos(){return this._appInfoList;},deleteFolder(){throw new Error('Unexpected persistent folder deletion');}};
}
try {
    set('one','apps',[first,second]);
    set('two','apps',[first,third,fourth,hidden]);
    set('two','excluded-apps',['org.example.Excluded.desktop']);
    set('two','categories',['Utility']);
    const before=snapshot();
    for (let n=0;n<2;n++) {
        const view=grid();
        const rendered=Array.from(loadGrid.call(view),i=>i.id);
        assert.deepEqual(rendered,['one','two']);
        assert.deepEqual(Array.from(view._folderIcons[1].view.getAllItems(),i=>i.id),[third,fourth]);
    }
    // Instrumented real FolderView._saveCurrentLayout made NO backend writes.
    assert.equal(writes,0,'passive Rodin redisplay changed persisted apps to '+
        JSON.stringify(get('two','apps'))+' and exclusions to '+JSON.stringify(get('two','excluded-apps')));
    assert.equal(emits,2,'projection still emits view-loaded');
    assert.equal(snapshot(),before);
    assert.deepEqual(get('two','apps'),[first,third,fourth,hidden]);

    // Preserve stock upstream duplicate-removal behavior with the new API.
    desktop='GNOME';
    const stock=grid();
    loadGrid.call(stock);
    assert.ok(writes>0);
    assert.deepEqual(get('two','apps'),[third,fourth,hidden]);
    assert.deepEqual(get('two','excluded-apps'),['org.example.Excluded.desktop',first]);
    console.log('PASS: two passive Rodin reloads preserve real GSettings bytes; stock GNOME still persists deduplication');
} finally {
    fs.rmSync(tmp,{recursive:true,force:true});
}
