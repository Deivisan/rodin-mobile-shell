"""Example for a Phosh settings page (GTK 3 Python), not a Phosh binary plugin."""
import json
from gi.repository import GLib


def fill(box, stdout, Gtk):
    """Call only with freshly completed local --cards output; returns a cleanup callback."""
    labels = []
    def clear():
        for label in labels:
            label.destroy()
        labels.clear()
        return GLib.SOURCE_REMOVE
    try:
        data = json.loads(stdout)
        if data['schema'] != 'org.rodin.host-capabilities/1' or data['scope'] != 'host-readonly':
            return clear
        for row in data['items']:
            label = Gtk.Label(label=row['title'] + ': ' + row['text'], xalign=0)
            box.pack_start(label, False, False, 0)
            label.show()
            labels.append(label)
    except (KeyError, TypeError, ValueError):
        clear()
    if labels:
        GLib.timeout_add_seconds(10, clear)
    return clear
