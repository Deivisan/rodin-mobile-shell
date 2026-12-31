#!/usr/bin/env python3
"""Application fixture: sandbox-only, no network, no real account data."""
import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, Gio
import sys
from pathlib import Path
tag = sys.argv[1]
app = Gtk.Application(application_id=f'org.rodin.lab.Fixture{tag}', flags=Gio.ApplicationFlags.NON_UNIQUE)
def open_window(app):
    window = Gtk.ApplicationWindow(application=app, title=f'Rodin QA — fixture {tag}')
    window.set_default_size(400, 700)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16, margin_top=72, margin_bottom=32, margin_start=24, margin_end=24)
    label=Gtk.Label(label=f'Rodin QA · janela {tag}')
    label.add_css_class('title-1')
    box.append(label)
    entry=Gtk.Entry(placeholder_text='Campo para teste de teclado')
    entry.set_size_request(-1, 56)
    box.append(entry)
    button=Gtk.Button(label='Fixture local')
    box.append(button)
    def record_focus(*unused):
        Path(f'/lab/fixture-{tag}-focus').write_text('entered focus\n')
    def record_entry(widget):
        Path(f'/lab/fixture-{tag}-entry').write_text(widget.get_text())
    def record_map(*unused):
        Path(f'/lab/fixture-{tag}-mapped').write_text('mapped\n')
    focus = Gtk.EventControllerFocus()
    focus.connect('enter', record_focus)
    entry.add_controller(focus)
    entry.connect('changed', record_entry)
    window.connect('map', record_map)
    window.set_child(box)
    window.maximize()
    window.set_focus(button)
    window.present()
app.connect('activate',open_window)
app.run([sys.argv[0]])
