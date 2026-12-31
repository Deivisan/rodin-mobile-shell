// SPDX-License-Identifier: GPL-2.0-or-later
// Exercise the full exported InputIndicator constructor + callbacks and the
// actual stream classifier. All data stays in memory; no microphone is opened.
import assert from 'node:assert/strict';
import vm from 'node:vm';
import fs from 'node:fs';
import path from 'node:path';
if (!process.argv[2]) throw Error('usage: node probe-input-status.mjs CHECKOUT [--baseline]');
const src=fs.readFileSync(path.join(process.argv[2],'js/ui/status/volume.js'),'utf8');
const baseline=process.argv[3]==='--baseline';
const x=src.indexOf('class InputIndicator extends VolumeIndicator');
const y=src.indexOf('\n});',x);assert.ok(x>=0&&y>x);
const a=src.indexOf('\n    _maybeShowInput() {'),b=src.indexOf('\n    }',a);assert.ok(a>=0&&b>a);
class Signals {
    constructor(){this.signals=new Map();}
    connect(name,fn){this.signals.set(name,fn);}
    connectObject(...args){for(let i=0;i<args.length-1;i+=2)this.connect(args[i],args[i+1]);}
    fire(name){this.signals.get(name)?.();}
}
class Label {constructor(props){Object.assign(this,props);this.clutter_text={};}}
class Indicator extends Signals {constructor(){
    super();this.quickSettingsItems=[];this._indicator={remove_style_class_name(){},add_style_class_name(){}};
}}
let env='GNOME-Rodin:GNOME',state,source,sourceState,apps,reads;
const session=Object.assign(new Signals(),{currentMode:'user',isGreeter:false,isLocked:false});
const layout=Object.assign(new Signals(),{size_class:0});
const mixer=Object.assign(new Signals(),{
    get_state:()=>state,get_default_source:()=>{reads++;return source;},
    get_sources:()=>[{state:sourceState}],
    get_source_outputs:()=>apps.map(id=>({get_application_id:()=>id})),
});
const ctx={Gvc:{MixerControlState:{READY:2},MixerStreamState:{RUNNING:4}},
    GLib:{getenv:()=>env},GObject:{BindingFlags:{SYNC_CREATE:1}},St:{Label},
    Pango:{EllipsizeMode:{NONE:0}},Clutter:{ActorAlign:{CENTER:1}},
    SizeClass:{XSMALL:0},Main:{sessionMode:session,layoutManager:layout},
    getMixerControl:()=>mixer,VolumeIndicator:Indicator,_:s=>s};
const classify=vm.runInNewContext('({'+src.slice(a,b+6)+'})._maybeShowInput',ctx);
class InputSlider extends Signals {
    constructor(control){super();this._control=control;}
    set stream(s){this._stream=s;classify.call(this);this.fire('stream-updated');}
    get stream(){return this._stream;}
    getIcon(){return null;}
    _sync(){this.visible=Boolean(this._stream&&this._showInput);this.fire('notify::visible');}
    bind_property(){}
}
ctx.InputStreamSlider=InputSlider;
const InputIndicator=vm.runInNewContext('('+src.slice(x,y+2)+')',ctx);
state=2;source={isMuted:false};sourceState=4;apps=['fixture.audio'];reads=0;
const i=new InputIndicator();
assert.equal(i._input.visible,true);const old=i._input.stream;
state=3;mixer.fire('state-changed');
if(baseline) {
    assert.equal(i._input.stream,old);assert.equal(i._input.visible,true);
    console.log('BASELINE: last capture and source still visible after failed mixer');
} else {
    const note=i._captureNote;
    assert.equal(note.reactive,false);assert.equal(note.clutter_text.line_wrap,true);
    assert.equal(i.quickSettingsItems.length,2);assert.equal(i._input.stream,null);
    assert.equal(note.text,'Audio input: mixer unavailable');
    reads=0;mixer.fire('default-source-changed');assert.equal(reads,0);
    state=2;source=null;mixer.fire('state-changed');assert.equal(note.text,'Audio input: no default source');
    source=old;sourceState=0;mixer.fire('default-source-changed');assert.equal(note.text,'Audio input: no capture observed');
    sourceState=4;apps=['org.PulseAudio.pavucontrol'];classify.call(i._input);
    assert.equal(note.text,'Audio input: no capture observed');
    apps=['fixture.audio'];classify.call(i._input);assert.equal(note.text,'Audio input: capture stream observed');
    session.isLocked=true;session.fire('updated');assert.equal(note.visible,false);assert.equal(note.text,'');
    session.isLocked=false;session.currentMode='gdm';session.fire('updated');assert.equal(note.visible,false);
    session.currentMode='user';layout.size_class=3;layout.fire('notify::size-class');assert.equal(note.visible,false);
    layout.size_class=0;layout.fire('notify::size-class');assert.equal(note.visible,true);
    assert.equal(note.text,'Audio input: capture stream observed');assert.ok(!note.text.includes('fixture'));
    env='GNOME';const stock=new InputIndicator();assert.equal(stock.quickSettingsItems.length,1);
    state=3;mixer.fire('state-changed');assert.equal(stock._input.stream,old);
    console.log('PASS: stale source cleared; unavailable/no source/no observed capture/observed stream, late events, excluded monitor apps, stock, lock and docked');
}
