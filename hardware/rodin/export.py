#!/usr/bin/env python3
"""Host Rodin → one-shot read-only JSON for native shell indicators. No daemon or writes."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time
import uuid

from presentation import ROOT, MAX_AGE_MS, HOST_READOUTS, classify, read_json

SCHEMA = 'org.rodin.host-capabilities/1'
KERNEL = '6.6.166-android15-8-maybe-dirty-rodin-arch1'
MARKER = 'rodin-arch-root94-populated-2026-12-25'


def now_ms():
    return time.clock_gettime_ns(time.CLOCK_BOOTTIME) // 1_000_000


def read(path, limit=8192):
    """Bounded reads. Missing, truncated, bad encoding and permission failures are unknown."""
    try:
        with path.open('rb') as f:
            raw = f.read(limit + 1)
        return raw.decode('ascii').strip() if len(raw) <= limit else ''
    except (OSError, UnicodeError):
        return ''


def integer(path):
    raw = read(path, 24)
    return int(raw) if re.fullmatch(r'-?[0-9]{1,12}', raw) else None


def native_identity(root, target):
    # A catalog assertion, hostname, generic MT6899 DT, Android property or environment
    # variable alone cannot select Rodin. Exact released image/marker, system and
    # root mount must agree; another supported image needs its own receipt.
    osid = re.search(r'^ID=(?:"(archarm|arch)"|(archarm|arch))$',
                     read(root / 'etc/os-release'), re.M)
    mounts = (read(root / 'proc/self/mountinfo', 1024*1024)).splitlines()
    mount_ok = any(len((a := line.partition(' - '))[0].split()) >= 6
                   and a[0].split()[3:5] == ['/', '/']
                   and a[2].split()[:2] == ['ext4', '/dev/sdc94'] for line in mounts)
    if not (osid and mount_ok and not (root/'run/systemd/container').exists()
            and read(root/'proc/1/comm') == 'systemd'
            and read(root/'etc/rodin-persist-marker') == MARKER
            and read(root/'proc/sys/kernel/osrelease') == KERNEL
            and read(root/'run/rodin-boot-tag') == target['cohort_tag']
            and 'mediatek,mt6899' in read(root/'sys/firmware/devicetree/base/compatible').lower().split('\x00')):
        return None
    # Generic MT6899 model (the recorded DT) leaves regional SKU unknown. Never
    # infer it from the shell's language, phone marketing name or radio features.
    model = read(root/'sys/firmware/devicetree/base/model').rstrip('\x00')
    sku = 'poco-x7-pro-global' if model == 'POCO X7 Pro Global' else None
    return dict(platform='arch-native', codename='rodin', soc='mt6899',
                kernel_base='6.6.166', cohort_tag=target['cohort_tag'], product=sku)


def boot_epoch(root):
    try:
        boot = uuid.UUID(read(root / 'proc/sys/kernel/random/boot_id'))
        if boot.int == 0:
            return None
        return hashlib.sha256(b'rodin-host-cap-v1:' + boot.bytes).hexdigest()[:24]
    except ValueError:
        return None


def iw_link():
    # No association, scan, address, SSID, peer MAC or network request. Optional
    # read of existing nl80211 link information, never during automatic discovery.
    try:
        p = subprocess.run(['/usr/bin/iw','dev','wlan0','link'], capture_output=True,
                           timeout=1.0, env={'LC_ALL':'C'}, check=False)
        if p.returncode == 0:
            return p.stdout.decode('ascii', 'replace').splitlines()[0]
    except (IndexError, OSError, subprocess.TimeoutExpired):
        pass
    return ''


def sample(catalog, root=Path('/'), *, wifi=None, clock=now_ms, only=None):
    identity = native_identity(root, catalog['target'])
    epoch = boot_epoch(root) if identity else None
    start = clock()
    dated = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='milliseconds')
    obs, measures, problems = {}, {}, {}
    def add(cid, facts, value, unit, source):
        obs[cid] = dict(origin='native', epoch=epoch, observed_ms=start, facts=facts)
        measures[cid] = (value, unit, source)
    if identity and epoch:
        # A 0% BMS reading is valid; cannot be derived from an unreadable file.
        if only in (None, 'power.battery_level'):
            pack = root/'sys/class/power_supply/bms'
            capacity = integer(pack/'capacity')
            if capacity is not None and 0 <= capacity <= 100:
                add('power.battery_level', dict(correct_pack=True, fresh_capacity=True, valid_percent=True),
                    capacity, '%', 'power_supply:bms/capacity')
        if only in (None, 'display.brightness_read'):
            led = root/'sys/class/leds/lcd-backlight'
            limit = integer(led/'max_brightness')
            level = integer(led/'brightness')
            if limit is not None and level is not None and 0 < limit <= 2**31-1 and 0 <= level <= limit:
                add('display.brightness_read', dict(panel_led=True, valid_range=True, fresh_level=True),
                    round(100*level/limit, 1), '%', 'leds:lcd-backlight/brightness,max_brightness')
        if only in (None, 'thermal.sensor'):
            zones = [z for z in (root/'sys/class/thermal').glob('thermal_zone[0-9]*') if read(z/'type')=='soc_max']
            if len(zones)==1:
                milli = integer(zones[0]/'temp')
                if milli is not None and -40000 <= milli <= 150000:
                    add('thermal.sensor', dict(sensor_identity=True, plausible_temp=True, fresh_sample=True),
                        milli/1000, '°C', 'thermal:soc_max/temp (m°C)')
        if only in (None, 'wifi.link'):
            net = root/'sys/class/net/wlan0'
            if wifi and ((net/'phy80211').is_dir() or (net/'wireless').is_dir()):
                line = wifi()
                if re.fullmatch(r'Connected to (?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2} \(on wlan0\)', line):
                    add('wifi.link', dict(wireless_interface=True, association_verified=True),
                        True, 'associated', 'nl80211:iw/wlan0/link')
                elif line == 'Not connected.':
                    problems['wifi.link'] = 'not_associated'
            elif not wifi:
                problems['wifi.link'] = 'link_query_not_requested'
    # Checking generation again prevents mixing records across an invalidated context.
    end, same_boot = clock(), bool(epoch and epoch == boot_epoch(root))
    snapshot = dict(identity=identity if same_boot else None, seat='host-readonly',
                    epoch=epoch, observations=obs)
    decisions = classify(catalog, snapshot, now_ms=end, epoch=epoch or 'unavailable', host_readonly=True)
    byid = {c['id']:c for c in catalog['capabilities']}
    rows = {}
    for dec in decisions:
        cid = dec['id']
        visible = dec['show']
        val, unit, source = measures[cid] if visible else (None, None, None)
        reason = dec['reason']
        if reason == 'no_current_native_evidence':
            reason = problems.get(cid, reason)
        rows[cid] = dict(title=byid[cid]['title'], state='measured' if visible else (
            'unsupported' if reason=='absent_by_design' else 'unavailable'),
            visible=visible, reason=reason, value=val, unit=unit, source=source,
            quality=('association_observed' if cid=='wifi.link' else 'provider_reported') if visible else 'no_reading',
            catalog_status=byid[cid]['native_status'], evidence=byid[cid]['sources'])
    return dict(schema=SCHEMA, view='snapshot', scope='host-readonly', allows_actions=False, identity=snapshot['identity'],
                epoch=epoch if same_boot else None, observed_utc=dated, sampled_boottime_ms=start,
                expires_boottime_ms=start+MAX_AGE_MS, capabilities=rows)


def cards(report):
    """Fresh in-process projection only. No input / old snapshot is accepted by CLI."""
    items = []
    for cid, r in report['capabilities'].items():
        if r['visible']:
            text = ('Conectado' if r['unit']=='associated' else
                    f"{r['value']:g}{' ' if r['unit']=='°C' else ''}{r['unit']}")
            items.append(dict(id=cid, title=r['title'], text=text, source=r['source']))
    return dict(schema=SCHEMA, view='cards', scope='host-readonly', items=items,
                observed_utc=report['observed_utc'], sampled_boottime_ms=report['sampled_boottime_ms'],
                expires_boottime_ms=report['expires_boottime_ms'], epoch=report['epoch'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wifi-link', action='store_true', help='consultar associação nl80211 atual sem scan')
    parser.add_argument('--cards', action='store_true', help='somente indicadores com valor; nunca ações')
    parser.add_argument('--only', choices=sorted(HOST_READOUTS), help='não ler os outros provedores')
    args = parser.parse_args()
    result = sample(read_json(ROOT/'catalog.json'), wifi=iw_link if args.wifi_link else None, only=args.only)
    print(json.dumps(cards(result) if args.cards else result,
                     ensure_ascii=False, allow_nan=False, separators=(',', ':')))


if __name__=='__main__':
    main()
