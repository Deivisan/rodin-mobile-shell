// SPDX-License-Identifier: GPL-2.0-or-later
// Execute the packaged GJS lifecycle with a mock bus/main loop and pending
// children. Never probe local hardware or launch processes in this test.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';

const src = readFileSync(new URL('../rodinBatteryReadout.js', import.meta.url), 'utf8')
    .replace(/^import .*;$/gm,'').replace(/^export /gm,'');
const timers = new Map(), children = [], calls = [];
let nextID=0, exists=true;
class Signal {
    handlers = new Map();
    connectObject(key, fn) { this.handlers.set(key,fn); }
    connect(key, fn) { this.handlers.set(key,fn); }
    emit(key,...args) { this.handlers.get(key)?.(this,...args); }
}
const host=new Signal(),stock=new Signal(),session=new Signal(),login=new Signal();
Object.assign(host,{mapped:false});
Object.assign(stock,{visible:false});
Object.assign(session,{currentMode:'user',isLocked:false,isGreeter:false});
const label={text:'',visible:false,hide(){this.visible=false;},show(){this.visible=true;}};
const Gio={
    Cancellable:class {cancel(){this.cancelled=true;}},
    SubprocessFlags:{STDOUT_PIPE:1,STDERR_SILENCE:2},Subprocess:{new(argv){
        calls.push([...argv]);
        const child={
            communicate_utf8_async(_,c,cb){this.cancel=c;this.cb=cb;},
            communicate_utf8_finish(){return [true,this.stdout,''];},
            get_successful(){return this.ok;},
            force_exit(){this.killed=true;},
            finish(output,ok=true){this.stdout=output;this.ok=ok;this.cb(this,{});},
        };
        children.push(child);return child;
    }},
};
const GLib={Source:{remove:id=>timers.delete(id)},SOURCE_REMOVE:false,PRIORITY_DEFAULT:0,
    FileTest:{IS_REGULAR:1},file_test:()=>exists,timeout_add(_,ms,fn){
        timers.set(++nextID,{ms,fn});return nextID;
    }};
const [attach,parse]=vm.runInNewContext(src+'\n[attachBatteryReadout,percentageFromSample]',
    {Gio,GLib,Main:{sessionMode:session},getLoginManager:()=>login,Intl,Date});
function report(text,extra={}) {
    return {schema:'org.rodin.host-capabilities/1',view:'cards',scope:'host-readonly',
        epoch:'a'.repeat(24),observed_utc:new Date().toISOString(),
        sampled_boottime_ms:100,expires_boottime_ms:15100,
        items:[{id:'power.battery_level',source:'power_supply:bms/capacity',text}],...extra};
}
function tick(ms) {
    const pair=[...timers].find(([,t])=>t.ms===ms);assert.ok(pair,'missing timer '+ms);
    timers.delete(pair[0]);pair[1].fn();
}
for(const value of ['0%','85%','100%'])
    assert.equal(parse(JSON.stringify(report(value))),Number(value.slice(0,-1)));
for(const r of [null,{},report(''),report('101%'),report('-3%'),report('9%\n '),
    report('12%',{scope:'device-scanout'}),report('12%',{epoch:null}),report('8%',{items:[]}),
    report('12%',{observed_utc:'2019-01-01T00:00:00Z'}),report('12%',{expires_boottime_ms:101}),
    report('12%',{items:[{id:'power.charging',source:'usb',text:'plugged in'}]})])
    assert.equal(parse(JSON.stringify(r)),null);
attach(host,stock,label);
assert.equal(calls.length,0,'closed QS');
host.mapped=true;host.emit('notify::mapped');
assert.deepEqual(calls[0],['/usr/bin/python3','-E','-s','-B',
    '/usr/share/gnome-rodin/host-capabilities/export.py','--only','power.battery_level','--cards']);
children.at(-1).finish(JSON.stringify(report('0%')));
assert.ok(label.visible && label.text.includes('0%'));
tick(10000);assert.equal(label.visible,false);
const late=children.at(-1);
tick(1500);assert.ok(late.killed && late.cancel.cancelled);
late.finish(JSON.stringify(report('99%')));assert.equal(label.visible,false);
tick(10000);children.at(-1).finish(JSON.stringify(report('26%')));
assert.ok(label.text.includes('26%'));
stock.visible=true;stock.emit('notify::visible');assert.equal(label.visible,false);assert.equal(timers.size,0);
stock.visible=false;stock.emit('notify::visible');const preSleep=children.at(-1);
login.emit('prepare-for-sleep',true);assert.ok(preSleep.killed);assert.equal(timers.size,0);
preSleep.finish(JSON.stringify(report('32%')));assert.equal(label.visible,false);
login.emit('prepare-for-sleep',false);const preLock=children.at(-1);
session.isLocked=true;session.emit('updated');assert.ok(preLock.killed);
exists=false;session.isLocked=false;session.emit('updated');const n = calls.length;
tick(10000);assert.equal(calls.length,n,'missing producer');assert.equal(label.visible,false);
exists=true;tick(10000);children.at(-1).finish(JSON.stringify(report('43%')),false);assert.equal(label.visible,false);
tick(10000);const preClose=children.at(-1);
host.mapped=false;host.emit('notify::mapped');assert.ok(preClose.killed && !label.visible);assert.equal(timers.size,0);
host.emit('destroy');
preClose.finish(JSON.stringify(report('66%')));assert.equal(label.visible,false);
console.log('PASS: 0/85/100%, invalid data/age, UPower dedup, failure, timeout, suspend, lock, close, late completions');
