import {test, expect} from 'bun:test';
import {fromDisplayConfig, safePanel, appAllowed} from '../rodinProfile.js';

const spec = ['DSI-1', 'vendor', 'panel', ''];
const mode = ['n',1220,2712,60,3,[2.5,3,3.125],{'is-current':true}];
function state(conn='DSI-1', builtin=true, trans=0, scale=3.125) {
    const m = [[ [conn,...spec.slice(1)], [mode], {'is-builtin':builtin} ]];
    const l = [[0,0,scale,trans,true,[m[0][0]],{}]];
    return fromDisplayConfig(m,l);
}
test('outward Rodin DSI mask, rounded stage dimensions', () => {
    expect(safePanel(state(),390,868)).toEqual({left:182,right:208,height:33});
    expect(safePanel(state('DSI',true,0,2.5),488,1085)).toEqual({left:228,right:260,height:41});
});
test('no cutout guessed on nested, external, rotated, secondary or resized sessions', () => {
    for (const bad of [state('Meta-0'),state('DP-1'),state('DSI-1',false),
        state('DSI-1',true,2),state('DSI-1',true,1),{...state(),primary:false},
        {...state(),scale:0},{...state(),single:false},{...state(),modeWidth:1080}])
        expect(safePanel(bad,390,868)).toBeNull();
    expect(safePanel(state(),450,1000)).toBeNull();
    expect(safePanel(state(),868,390)).toBeNull();
});
test('current mode, private props, nonmirrored group all required', () => {
    expect(fromDisplayConfig([[spec,[mode],{}]],[[0,0,3,0,true,[spec],{}]])).toBeNull();
    expect(fromDisplayConfig([[spec,[mode],{'is-builtin':true}]],[[0,0,3,0,true,[spec,spec],{}]])).toBeNull();
    expect(fromDisplayConfig([[spec,[],{'is-builtin':true}]],[[0,0,3,0,true,[spec],{}]])).toBeNull();
    expect(fromDisplayConfig([],[])).toBeNull();
});
test('only explicit real user apps; fixtures/generic openers excluded', () => {
    for (const id of ['firefox.desktop','org.telegram.desktop.desktop','ai.opencode.desktop.dev.desktop','vlc.desktop'])
        expect(appAllowed(id)).toBe(true);
    for (const id of ['rodin-qa-A.desktop','firefox.desktop.backup','fake.opencode.desktop','org.qt.V4L2.desktop'])
        expect(appAllowed(id)).toBe(false);
});

import {seamDirection} from '../rodinProfile.js';
test('genuine two-window seams accept touches from both halves', () => {
    const a={x:0,y:33,width:390,height:400},b={x:0,y:433,width:390,height:403};
    expect(seamDirection(a,b,'top',195,430)).toBe('S');
    expect(seamDirection(b,a,'bottom',195,438)).toBe('N');
    const l={x:20,y:0,width:180,height:600},r={x:200,y:0,width:185,height:600};
    expect(seamDirection(l,r,'left',198,305)).toBe('E');
    expect(seamDirection(r,l,'right',205,305)).toBe('W');
});
test('headers, app body, outer bounds and nonadjacent frames never captured', () => {
    const a={x:0,y:33,width:390,height:400},b={x:0,y:433,width:390,height:403};
    for (const [x,y] of [[20,430],[195,200],[195,455],[350,500],[NaN,433]])
        expect(seamDirection(a,b,'top',x,y)).toBeNull();
    expect(seamDirection(a,{...b,y:443},'top',195,432)).toBeNull();
    expect(seamDirection(a,b,'right',195,431)).toBeNull();
    expect(seamDirection(a,b,'top',195,33)).toBeNull();
});
