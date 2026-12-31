// GNOME Shell/GJS example: existing popup section, newly completed --cards stdout.
// Destroy on close/resume; stale or malformed responses clear the affected section.
import GLib from 'gi://GLib';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

export function fill(section, stdout) {
    const items = [];
    function clear() {
        for (const item of items.splice(0)) item.destroy();
        return GLib.SOURCE_REMOVE;
    }
    try {
        const data = JSON.parse(stdout);
        if (data.schema !== 'org.rodin.host-capabilities/1' || data.scope !== 'host-readonly'
            || !Array.isArray(data.items)) return clear;
        for (const item of data.items) {
            const row = new PopupMenu.PopupMenuItem(item.title + ': ' + item.text, {reactive: false});
            section.addMenuItem(row);
            items.push(row);
        }
    } catch (_) { clear(); }
    if (items.length) GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 10, clear);
    return clear;
}
