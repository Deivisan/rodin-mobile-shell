#!/usr/bin/python
"""Read and (optionally) VERIFY, never apply, a Mutter scale on one Rodin DSI."""
import argparse, json, math, re, sys
def plan(state, target=3.125):
    serial, monitors, logical, props = state
    if not math.isfinite(target) or not 1 <= target <= 5:
        raise ValueError('escala fora do intervalo 1..5')
    if len(logical) != 1 or len(logical[0][5]) != 1 or not logical[0][4]:
        raise ValueError('saída única primária e não espelhada obrigatória')
    x,y,scale,transform,_,specs,_ = logical[0]
    connector = specs[0][0]
    found = next((e for e in monitors if e[0] == specs[0]), None)
    if not found or not re.fullmatch(r'DSI(?:-\d+)?',connector) or found[2].get('is-builtin') is not True:
        raise ValueError('não é o DSI interno identificado; monitor virtual não é o aparelho')
    active = [m for m in found[1] if m[6].get('is-current') is True]
    if (transform != 0 or len(active)!=1 or tuple(active[0][1:3])!=(1220,2712) or
            props.get('layout-mode',1)!=1):
        raise ValueError('exige modo lógico, retrato normal e modo ativo 1220×2712')
    mode = active[0]
    choices = sorted({float(s) for s in mode[5] if math.isfinite(s) and 1 <= s <= 5})
    if not choices:
        raise ValueError('Mutter não anunciou escalas válidas')
    chosen=min(choices,key=lambda s:(abs(s-target),abs(s-scale),-s))
    return dict(serial=serial,connector=connector,mode=mode[0],current=scale,
                supported=choices,chosen=chosen,logical=[round(1220/chosen),round(2712/chosen)],
                left=math.floor(571/chosen),right=math.ceil(649/chosen),top=math.ceil(102/chosen),x=x,y=y)
def main():
    from gi.repository import Gio, GLib
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--target',type=float,default=3.125)
    ap.add_argument('--verify',action='store_true',help='Mutter VERIFY method 0 (no apply/persist)')
    args=ap.parse_args()
    bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
    def call(name,params=None):
        return bus.call_sync('org.gnome.Mutter.DisplayConfig','/org/gnome/Mutter/DisplayConfig',
                'org.gnome.Mutter.DisplayConfig',name,params,None,Gio.DBusCallFlags.NO_AUTO_START,2500,None)
    p=plan(call('GetCurrentState').unpack(),args.target)
    if args.verify:
        ms=[(p['x'],p['y'],p['chosen'],0,True,[(p['connector'],p['mode'],{})])]
        call('ApplyMonitorsConfig',GLib.Variant('(uua(iiduba(ssa{sv}))a{sv})',(p['serial'],0,ms,{})))
        p['verified_by_mutter']=True
    print(json.dumps(p,ensure_ascii=False))
if __name__=='__main__':
    try: main()
    except Exception as exc:
        print(f'INDISPONÍVEL: {exc}',file=sys.stderr);sys.exit(2)
