// SPDX-License-Identifier: GPL-2.0-or-later
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import {getLoginManager} from '../misc/loginManager.js';
import * as Main from './main.js';

const PROVIDER = '/usr/share/gnome-rodin/host-capabilities/export.py';
// No shell, implicit PATH, env hook, sysfs write, radio query or saved JSON.
const ARGV = ['/usr/bin/python3', '-E', '-s', '-B', PROVIDER,
    '--only', 'power.battery_level', '--cards'];
const INTERVAL_MS = 10_000;
const TIMEOUT_MS = 1500;

// --cards contains only host samples that pass the common Rodin identity/age
// gate. Take no text or markup from arbitrary titles and never convert null to 0.
export function percentageFromSample(stdout, now = Date.now()) {
    if (typeof stdout !== 'string' || stdout.length > 4096)
        return null;
    let s;
    try { s = JSON.parse(stdout); } catch { return null; }
    if (s?.schema !== 'org.rodin.host-capabilities/1' || s.view !== 'cards' ||
        s.scope !== 'host-readonly' || !/^[a-f0-9]{24}$/.test(s.epoch ?? '') ||
        !Array.isArray(s.items) || s.items.length !== 1)
        return null;
    const age = now - Date.parse(s.observed_utc);
    const ttl = s.expires_boottime_ms - s.sampled_boottime_ms;
    if (!Number.isSafeInteger(s.sampled_boottime_ms) || s.sampled_boottime_ms < 0 ||
        !Number.isSafeInteger(s.expires_boottime_ms) || ttl !== 15_000 ||
        !Number.isFinite(age) || age < 0 || age > TIMEOUT_MS)
        return null;
    const item = s.items[0];
    if (item?.id !== 'power.battery_level' || item.source !== 'power_supply:bms/capacity' ||
        typeof item.text !== 'string' || !/^(?:0|[1-9][0-9]?|100)%$/.test(item.text))
        return null;
    return Number(item.text.slice(0, -1));
}

export function attachBatteryReadout(host, stock, label) {
    let run, refreshId = 0, sleeping = false, disposed = false;
    const allowed = () => !disposed && !sleeping && host.mapped && !stock.visible &&
        Main.sessionMode.currentMode === 'user' && !Main.sessionMode.isLocked && !Main.sessionMode.isGreeter;
    const remove = id => { if (id) GLib.Source.remove(id); };
    const later = (ms, cb) => GLib.timeout_add(GLib.PRIORITY_DEFAULT, ms, () => {
        cb();
        return GLib.SOURCE_REMOVE;
    });
    function clear() {
        remove(refreshId);
        refreshId = 0;
        label.hide();
        label.text = '';
        if (run) {
            const old = run;
            run = null; // Invalidate callbacks from the previous map/suspend.
            remove(old.deadline);
            old.cancel.cancel();
            old.proc.force_exit();
        }
    }
    function sample() {
        clear();
        if (!allowed())
            return;
        // Never cache a value across cycles. Only sample when the QS is mapped.
        refreshId = later(INTERVAL_MS, () => { refreshId = 0; sample(); });
        if (!GLib.file_test(PROVIDER, GLib.FileTest.IS_REGULAR))
            return;
        let proc;
        try {
            proc = Gio.Subprocess.new(ARGV,
                Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE);
        } catch { return; }
        const token = {proc, cancel:new Gio.Cancellable(), deadline:0};
        run = token;
        token.deadline = later(TIMEOUT_MS, () => {
            if (run !== token)
                return;
            run = null;
            token.cancel.cancel();
            proc.force_exit();
        });
        proc.communicate_utf8_async(null, token.cancel, (source, result) => {
            let output;
            try {
                const [, stdout] = source.communicate_utf8_finish(result);
                if (source.get_successful())
                    output = stdout;
            } catch { /* Unavailable/timeout: no reading. */ }
            if (run !== token)
                return;
            remove(token.deadline);
            run = null;
            const value = percentageFromSample(output);
            if (value === null || !allowed())
                return;
            label.text = 'BMS: ' + new Intl.NumberFormat(undefined,
                {style:'percent'}).format(value / 100);
            label.show();
        });
    }
    host.connectObject('notify::mapped', sample, host);
    stock.connectObject('notify::visible', sample, host);
    Main.sessionMode.connectObject('updated', sample, host);
    getLoginManager().connectObject('prepare-for-sleep', (_manager, value) => {
        sleeping = value;
        sample();
    }, host);
    host.connect('destroy', () => { disposed = true; clear(); });
    sample();
}
