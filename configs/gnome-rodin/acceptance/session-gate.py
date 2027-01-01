#!/usr/bin/python3
"""Read-only receipts: fingerprint a CI payload; observe one running GNOME seat; never deploy or lock."""
import argparse
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import time

SCHEMA = 'org.rodin.gnome-session-gate/2'
FILES = ('usr/bin/gnome-shell', 'usr/lib/gnome-shell/libshell-51.so',
         'usr/lib/libmutter-51.so.0.0.0', 'usr/share/gnome-shell/gnome-shell-osk-layouts.gresource',
         'usr/share/wayland-sessions/gnome-rodin.desktop', 'usr/bin/gnome-rodin-display',
         'usr/share/gnome-background-properties/gnome-rodin.xml',
         'usr/share/backgrounds/gnome-rodin/horizonte.svg',
         *('usr/share/gnome-rodin/host-capabilities/' + n
           for n in ('export.py', 'presentation.py', 'catalog.json')))
REQUIRED=('profile','loaded_shell_inode','payload_hashes_match','single_builtin_dsi','same_compositor_owner',
          'local_active_wayland_seat','same_logind_session','native_host_cohort')
CASES = ('home-and-grid', 'osk-text-in-gtk-and-terminal', 'qs-and-bms', 'panel-light-dark', 'physical-touch', 'lock-and-return')


def sha(stream):
    result = hashlib.sha256()
    for block in iter(lambda: stream.read(65536), b''):
        result.update(block)
    return result.hexdigest()


def fingerprint(archive):
    with archive.open('rb') as stream:
        arch_sha = sha(stream)
    values = {}
    # Read named regular files from the archive once. No extraction to the system.
    proc = subprocess.Popen(['zstd', '-dc', '--', str(archive)], stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL)
    try:
        with tarfile.open(fileobj=proc.stdout, mode='r|') as tar:
            for member in tar:
                name = member.name.removeprefix('./')
                if name not in FILES:
                    continue
                if name in values or not member.isfile() or not 0 < member.size <= 64 << 20:
                    raise ValueError('invalid or duplicate payload member')
                with tar.extractfile(member) as entry:
                    values[name] = sha(entry)
        proc.stdout.close()
        if proc.wait() != 0:
            raise ValueError('invalid zstd archive')
    finally:
        if proc.poll() is None:
            proc.kill(); proc.wait()
    return dict(schema=SCHEMA, kind='artifact', artifact_sha256=arch_sha,
                files=values, missing=sorted(set(FILES) - values.keys()))


def validate_ref(ref):
    good = lambda s: isinstance(s, str) and re.fullmatch('[0-9a-f]{64}', s) is not None
    if (ref.get('schema') != SCHEMA or ref.get('kind') != 'artifact' or not good(ref.get('artifact_sha256'))
            or set(ref.get('files', {})) != set(FILES) or not all(map(good, ref['files'].values()))):
        raise ValueError('expected a complete candidate fingerprint, not the previous unpatched build')


def valid_scale(s):
    # Mutter reports doubles, but a boolean is not a scale in a saved JSON receipt.
    return type(s) in (int, float) and 1 <= s <= 5 and math.isfinite(s)


# Preserve parsing of the existing v2 receipts, but the old "logical" value
# was a computation, not an observation. Never relabel it as an observed viewport.
LEGACY_DISPLAY_KEYS = {'scale', 'announced_scales', 'native_px', 'logical'}
CURRENT_DISPLAY_KEYS = {'scale', 'announced_scales', 'native_px', 'expected_logical_px',
                        'output_connector', 'transform', 'layout_mode', 'layout_mode_source', 'viewport'}
NOT_OBSERVED = {'state': 'NOT_OBSERVED', 'logical_px': None, 'source': None}


def valid_display(value):
    if not isinstance(value, dict):
        return False
    keys = set(value)
    if keys not in (LEGACY_DISPLAY_KEYS, CURRENT_DISPLAY_KEYS):
        return False
    legacy = keys == LEGACY_DISPLAY_KEYS
    s = value.get('scale')
    choices = value.get('announced_scales')
    native = value.get('native_px')
    expected = value.get('logical' if legacy else 'expected_logical_px')
    if not (valid_scale(s) and isinstance(choices, list) and 0 < len(choices) <= 128
            and all(valid_scale(n) for n in choices) and choices == sorted(set(choices))
            and any(math.isclose(s, n, rel_tol=0, abs_tol=1e-6) for n in choices)
            and isinstance(native, list) and all(type(n) is int for n in native)
            and native == [1220, 2712] and isinstance(expected, list)
            and all(type(n) is int for n in expected)
            and expected == [round(n/s) for n in native]):
        return False
    if legacy:
        return True
    connector = value.get('output_connector')
    # This reader only calls DisplayConfig.GetCurrentState. It has no independent
    # viewport measurement and must not accept a caller-injected OBSERVED record.
    return (isinstance(connector, str) and re.fullmatch(r'DSI(-[0-9]+)?', connector) is not None
            and type(value.get('transform')) is int and value['transform'] == 0
            and type(value.get('layout_mode')) is int and value['layout_mode'] == 1
            and value.get('layout_mode_source') in ('DISPLAYCONFIG', 'DEFAULT_IF_UNSPECIFIED')
            and value.get('viewport') == NOT_OBSERVED)


def display_review(value):
    legacy = set(value) == LEGACY_DISPLAY_KEYS
    return dict(expected_logical_px=value['logical' if legacy else 'expected_logical_px'],
                output_connector=value.get('output_connector'), transform=value.get('transform'),
                layout_mode=value.get('layout_mode'), layout_mode_source=value.get('layout_mode_source'),
                output_identity='UNRECORDED_LEGACY' if legacy else 'MATCHED_DISPLAYCONFIG',
                viewport=dict(NOT_OBSERVED), geometry_acceptance='NOT_OBSERVED')


def bound_session(lookup, caller, compositor):
    # The user's D-Bus (and UID) may be shared by several graphical sessions.
    # No binding for a systemd user service/SSH client -> insufficient evidence.
    first, second = lookup(caller), lookup(compositor)
    return first if first and first != '/' and first == second else None


def display_evidence(state):
    _, monitors, logical, props = state
    layout_mode = props.get('layout-mode', 1)
    if len(logical) != 1 or type(layout_mode) is not int or layout_mode != 1:
        return None
    _,_,scale,transform,primary,specs,_ = logical[0]
    if not primary or type(transform) is not int or transform != 0 or len(specs) != 1 or not valid_scale(scale):
        return None
    spec = specs[0]
    if len(spec) != 4 or not re.fullmatch(r'DSI(-[0-9]+)?',spec[0]):
        return None
    targets=[m for m in monitors if m[0]==spec and m[2].get('is-builtin') is True]
    if len(targets)!=1:
        return None
    modes=[m for m in targets[0][1] if m[6].get('is-current') is True]
    if len(modes)!=1 or tuple(modes[0][1:3])!=(1220,2712):
        return None
    # No display serial, model, manufacturer or other connectors in the output.
    # DisplayConfig's native mode and scale establish an expected size only;
    # round(native / scale) does not read the compositor's actual viewport.
    choices=sorted({s for s in modes[0][5] if valid_scale(s)})
    evidence=dict(native_px=[1220,2712],scale=scale,announced_scales=choices,
                  expected_logical_px=[round(1220/scale),round(2712/scale)],
                  output_connector=spec[0],transform=transform,layout_mode=layout_mode,
                  layout_mode_source='DISPLAYCONFIG' if 'layout-mode' in props else 'DEFAULT_IF_UNSPECIFIED',
                  viewport=dict(NOT_OBSERVED))
    return evidence if valid_display(evidence) else None


def same_mappings(proc):
    # Kernel inode+device, not merely a filename in /proc maps. Avoid exporting unrelated paths.
    wanted={k:(proc/'root'/k).stat() for k in FILES[1:3]}
    matches=set()
    with (proc/'maps').open() as stream:
        for line in stream:
            v=line.rstrip().split(None,5)
            if len(v)!=6:
                continue
            k=v[5].removeprefix('/')
            if k not in wanted:
                continue
            info=wanted[k]
            if (os.major(info.st_dev),os.minor(info.st_dev),info.st_ino)==(
                *(int(n,16) for n in v[3].split(':')),int(v[4])):
                matches.add(k)
    return matches==set(wanted)


def capture(ref, wait_seconds=0):
    validate_ref(ref)
    if not 0 <= wait_seconds <= 60:
        raise ValueError('observe-lock must be 0..60 seconds')
    r=dict(schema=SCHEMA,kind='session',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
           artifact_sha256=ref['artifact_sha256'],qualifies_physical=False,
           checks={},physical_tests={k:'NOT_TESTED' for k in CASES})
    checks=r['checks']
    checks['profile']='GNOME-Rodin' in os.environ.get('XDG_CURRENT_DESKTOP','').split(':')
    if not checks['profile'] or not os.environ.get('DBUS_SESSION_BUS_ADDRESS'):
        return r
    try:
        from gi.repository import GLib,Gio
        sb=Gio.bus_get_sync(Gio.BusType.SESSION,None); sy=Gio.bus_get_sync(Gio.BusType.SYSTEM,None)
    except Exception as exc:
        r['unavailable']=type(exc).__name__
        return r
    def call(bus,name,path,iface,method,fmt=None,vals=None):
        args=GLib.Variant(fmt,vals) if fmt else None
        return bus.call_sync(name,path,iface,method,args,None,Gio.DBusCallFlags.NO_AUTO_START,1500,None).unpack()
    def dbus(bus,m,arg):
        return call(bus,'org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus',m,'(s)',(arg,))[0]
    dname='org.gnome.Mutter.DisplayConfig'
    try:
        owner=dbus(sb,'GetNameOwner',dname)
        pid=dbus(sb,'GetConnectionUnixProcessID',owner)
        proc=Path('/proc')/str(pid)
        checks['loaded_shell_inode']=same_mappings(proc)
        hashes={}
        for k in FILES:
            with ((proc/'exe') if k==FILES[0] else proc/'root'/k).open('rb') as f:
                hashes[k] = sha(f)
        checks['payload_hashes_match']=hashes==ref['files']
        disp=display_evidence(call(sb,owner,'/org/gnome/Mutter/DisplayConfig',dname,'GetCurrentState'))
        r['display']=disp
        checks['single_builtin_dsi']=disp is not None
        checks['same_compositor_owner']=dbus(sb,'GetNameOwner',dname)==owner
        logname='org.freedesktop.login1'
        logp='/org/freedesktop/login1'
        def lookup(request_pid):
            return call(sy,logname,logp,logname+'.Manager','GetSessionByPID','(u)',(request_pid,))[0]
        session=bound_session(lookup, os.getpid(), pid)
        checks['same_logind_session']=session is not None
        if not session:
            return r
        def prop(key):
            return call(sy,logname,session,'org.freedesktop.DBus.Properties','Get',
                        '(ss)',(logname+'.Session',key))[0]
        checks['local_active_wayland_seat']=(prop('Active') is True and prop('Remote') is False and
            prop('Type')=='wayland' and prop('Class')=='user' and prop('Seat')[0]=='seat0')
        checks['gdm_owner']=bool(dbus(sy,'NameHasOwner','org.gnome.DisplayManager'))
        same_root=(proc/'root').samefile('/')
        # Only use the known packaged host probe when the invoking root matches the compositor.
        # A separate chroot/SSH shell must not promote itself to the physical seat.
        epoch=None; capacity=None
        if same_root and checks['payload_hashes_match']:
            result=subprocess.run(['/usr/bin/python3','-E','-s','-B','/'+FILES[-3],
                '--only','power.battery_level','--cards'],capture_output=True,timeout=2,check=True)
            if len(result.stdout)<=4096:
                data=json.loads(result.stdout)
                if (data.get('schema')=='org.rodin.host-capabilities/1' and data.get('view')=='cards'
                        and data.get('scope')=='host-readonly' and
                        re.fullmatch('[0-9a-f]{24}',data.get('epoch') or '')):
                    epoch=data['epoch']
                    for i in data['items']:
                        if (i['id']=='power.battery_level' and i['source']=='power_supply:bms/capacity'
                                and re.fullmatch(r'(?:0|[1-9][0-9]?|100)%',i['text'])):
                            capacity=i['text']
        checks['native_host_cohort']=epoch is not None
        r['bms_reference']=capacity
        r['qualifies_physical']=all(checks.get(k) is True for k in REQUIRED)
        if r['qualifies_physical']:
            r['session_tag']=hashlib.sha256(f'{epoch}:{owner}:{pid}:{session}'.encode()).hexdigest()[:24]
        if wait_seconds and r['qualifies_physical'] and checks['gdm_owner']:
            # Observe ONLY. Neither triggers lock nor reads any prompt/secret.
            sequence=[]
            stop=time.monotonic()+wait_seconds
            while time.monotonic()<stop:
                locked=prop('LockedHint')
                if not sequence or sequence[-1]!=locked:
                    sequence.append(locked)
                if sequence==[False,True,False]:
                    break
                time.sleep(.3)
            r['lock_hint_cycle']=(sequence==[False,True,False] and dbus(sb,'GetNameOwner',dname)==owner)
            # LockedHint is not proof of PAM or visible screen. Manual evidence remains separate.
    except Exception as exc:
        # Do not print raw errors with local paths/IDs, or accidentally promote a partial run.
        r['qualifies_physical']=False
        r['unavailable']=type(exc).__name__
    return r


def review(first, last, marks):
    def valid(session):
        return (session.get('schema')==SCHEMA and session.get('kind')=='session'
                and session.get('qualifies_physical') is True and valid_display(session.get('display'))
                and all(session.get('checks',{}).get(k) is True for k in REQUIRED)
                and re.fullmatch('[0-9a-f]{24}', session.get('session_tag','')) is not None
                and re.fullmatch('[0-9a-f]{64}', session.get('artifact_sha256','')) is not None)
    if not valid(first) or not valid(last):
        raise ValueError('two eligible physical captures required')
    if any(first[k]!=last[k] for k in ('artifact_sha256','session_tag','display')):
        raise ValueError('session/payload/display changed during run')
    def ts(r): return datetime.datetime.fromisoformat(r['utc']).timestamp()
    if not 0 < ts(last)-ts(first) <= 3600:
        raise ValueError('capture order/window is invalid')
    tests={k:dict(result='NOT_TESTED') for k in CASES}
    for item in marks:
        v=item.split(':')
        if len(v)!=3 or v[0] not in CASES or v[1] not in ('pass','fail') or not re.fullmatch('[0-9a-f]{64}',v[2]):
            raise ValueError('expected CASE:pass|fail:SHA256 of sanitized evidence')
        k,status,digest=v
        if tests[k]['result']!='NOT_TESTED':
            raise ValueError('duplicate observation')
        if k=='lock-and-return' and status=='pass' and not (
                last.get('checks',{}).get('gdm_owner') is True and last.get('lock_hint_cycle') is True):
            raise ValueError('lock requires GDM and an observed false → true → false cycle')
        tests[k]=dict(result='OPERATOR_PASS' if status=='pass' else 'OPERATOR_FAIL', evidence_sha256=digest)
    return dict(schema=SCHEMA, kind='review', artifact_sha256=first['artifact_sha256'],
        session_tag=first['session_tag'], physical_tests=tests,
        display_evidence=display_review(first['display']),
        complete=all(t['result']=='OPERATOR_PASS' for t in tests.values()))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    subs=p.add_subparsers(dest='command',required=True)
    fp=subs.add_parser('fingerprint');fp.add_argument('archive',type=Path)
    cap=subs.add_parser('capture');cap.add_argument('reference',type=Path)
    cap.add_argument('--observe-lock',default=0,type=int,metavar='SECONDS')
    rev=subs.add_parser('review');rev.add_argument('before',type=Path);rev.add_argument('after',type=Path)
    rev.add_argument('--mark', action='append',default=[],metavar='CASE:pass|fail:SHA256')
    args=p.parse_args()
    if args.command=='fingerprint':
        result=fingerprint(args.archive);ok=not result['missing']
    elif args.command=='capture':
        result=capture(json.loads(args.reference.read_text()),args.observe_lock);ok=result['qualifies_physical']
    else:
        result=review(json.loads(args.before.read_text()),json.loads(args.after.read_text()),args.mark)
        ok=result['complete']
    print(json.dumps(result,sort_keys=True,ensure_ascii=False,indent=2))
    return 0 if ok else 3


if __name__=='__main__':
    try: sys.exit(main())
    except (OSError,KeyError,TypeError,ValueError,ImportError,tarfile.TarError) as exc:
        print('gate indisponível:',type(exc).__name__,file=sys.stderr);sys.exit(2)
