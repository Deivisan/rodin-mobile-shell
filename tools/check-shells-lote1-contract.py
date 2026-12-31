#!/usr/bin/env python3
"""Gate do staging conjunto dos 7 candidatos. Sem instalar, acessar hardware ou rede."""
import hashlib
import json
import os
import runpy
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.run(args, cwd=ROOT, check=True, capture_output=True, text=True, timeout=30).stdout


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def main():
    # Static audit for this layout only. Never open or enumerate the vendor
    # display class on the phone; mere reads have caused a kernel panic.
    denied = (b'mi_' + b'display', b'disp-' + b'dsi-0')
    tracked = run('git','ls-files','-z').split('\0')
    for name in tracked:
        if not name or name.startswith(('docs/','research/')) or Path(name).suffix.lower() in {
                '.md','.png','.mp4','.jpg','.webp','.asc'}:
            continue
        candidate = ROOT / name
        if not candidate.is_file() or candidate.is_symlink():
            continue
        data = candidate.read_bytes().lower()
        require(not any(token in data for token in denied),'revisar referência vendor proibida: '+name)
    source = ROOT / 'hardware/rodin'
    require(source.is_dir(), 'inclua a branch transversal de contrato no staging')
    catalog = json.loads((source / 'catalog.json').read_text())
    ids = [r['id'] for r in catalog['capabilities']]
    require(len(ids) == len(set(ids)), 'ID do catálogo repetido')
    for name in ('power.battery_level', 'display.brightness_read', 'wifi.link', 'input.fod'):
        require(ids.count(name) == 1, name)
    require((ROOT/'packaging/omarchy-rodin/panel-profile.json').read_bytes() ==
            (source/'panel-profile.json').read_bytes(), 'envelope Omarchy divergente')
    with tempfile.TemporaryDirectory(prefix='rodin-lote1-') as name:
        tmp = Path(name)
        first, second = tmp/'canonical', tmp/'gnome'
        first.mkdir()
        run('sh',str(source/'stage.sh'),str(first))
        stage = runpy.run_path(str(ROOT/'configs/gnome-rodin/stage-readout.py'))['stage']
        def offline(*args, **kwargs):
            raise RuntimeError('objeto do produtor ausente; execute em clone completo ou com os pins locais')
        with patch.dict(stage.__globals__, {'urlopen': offline}), patch.dict(os.environ, {'GIT_NO_LAZY_FETCH':'1'}):
            stage(second)
        # GNOME mantém uma cópia da MESMA versão em árvore privada; não substituir
        # por um helper diferente com o mesmo nome durante integração de pacotes.
        common = first/'usr/share/rodin-host-capabilities'
        gnome = second/'usr/share/gnome-rodin/host-capabilities'
        pins = {'export.py':'1ad3f68d180b365c28796bb40c7ef5748bf0e71dbe0b9dd3ac5cac083d61c815',
                'presentation.py':'612d6bdc1d4bbd9d80d9e6f4fad7282948a2aa1b243b5c6b06d166308558dd3c',
                'catalog.json':'87389a6f86eb02bcab1784ffd63c5168b6f0538f39d78811cdd31a17707aa756'}
        for file, pin in pins.items():
            for root in (source, common, gnome):
                require(hashlib.sha256((root/file).read_bytes()).hexdigest() == pin, 'hash: '+file)
        helper = ROOT/'packaging/glacier-rodin/host-status/qa/fixture-export.py'
        # Fixture local de sysfs/proc; nenhuma leitura de rádio/bateria/tela físicos.
        r = json.loads(run(sys.executable,str(helper),str(source),'baseline'))
        caps = r['capabilities']
        require(r['allows_actions'] is False and caps['power.battery_level']['value'] == 0 and
                caps['wifi.link']['value'] is True, 'fixture não preserva zero, associação ou escopo')
        require(caps['display.brightness_read']['source']=='leds:lcd-backlight/brightness,max_brightness',
                'fonte de brilho incompatível')
        r = json.loads(run(sys.executable,str(helper),str(source),'none'))
        require(r['capabilities']['wifi.link']['value'] is None and
                r['capabilities']['power.battery_level']['value'] is None, 'falha deve ficar desconhecida')
    print('PASS: IDs; envelope; exportador idêntico em dois estágios; leituras sintéticas; nenhuma escrita no telefone.')


if __name__ == '__main__':
    main()
