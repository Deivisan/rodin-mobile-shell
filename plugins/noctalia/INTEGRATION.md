# Integração no `Deivisan/rodin-mobile-shell`

Notas de integração das features mobile (brilho por LED, plugins, Dynamic Island).
Os caminhos abaixo já refletem a árvore deste repositório (`plugins/noctalia/dynamic-island`).

```
mobile-features/
├── INTEGRATION.md
├── patches/noctalia/0001-brightness-led-fallback.patch
├── udev/90-rodin-backlight.rules
├── packaging/bundle-noctalia-plugins.sh
├── plugins/
│   ├── rodin-dynamic-island/{plugin.toml,service.luau,layer.luau,README.md,translations/}
│   └── noctalia/
│       ├── media-island/            (cópia verbatim de notoxus/media-island 1.0.2, MIT)
│       └── dynamic-island -> ../rodin-dynamic-island
├── configs/noctalia/config.mobile.toml   (config mobile + plugins.enabled + brilho LED)
├── configs/noctalia/config.mobile.plugins-brightness.diff
└── tests/check_api_symbols.py
```

## 1. Brilho LED (`/sys/class/leds/lcd-backlight`)

### O que o código v5.8.0 faz (lido)

- `src/system/brightness_service.cpp:981-983`: `enumerateBacklights()` abre só `/sys/class/backlight`; se o diretório
  não existe, retorna imediatamente.
- `:219-235` / `:1006-1050`: `[brightness.monitor.<match>] backlight_device` só escolhe entre dispositivos já
  enumerados em `/sys/class/backlight` (compara o nome-base). Um caminho em `/sys/class/leds` nunca casa.
- `:1484-1503`: escrita via logind `SetBrightness` com subsistema fixo `"backlight"`; se falhar, escreve direto em
  `<sysfsPath>/brightness` (`:1505`).
- `:2204-2220`: `noctalia msg brightness-list-backlight-devices` lista só `/sys/class/backlight`.
- Não existe variável de ambiente nem chave para LED: o único `getenv` em `brightness_service.cpp` é `XDG_SESSION_ID`.
  `backlight_device` já existe, então o patch o reaproveita em vez de criar chave nova.

### O patch `patches/noctalia/0001-brightness-led-fallback.patch`

Um arquivo, `src/system/brightness_service.cpp`.

1. `enumerateBacklights()` não aborta quando `/sys/class/backlight` não existe; ao final chama `enumerateLedBacklights()`.
2. Para cada output pronto, escolhe um LED nesta ordem:
   1. `backlight_device` do monitor apontando para `/sys/class/leds/<nome>`, ou nome simples que só exista em `/sys/class/leds`;
   2. `NOCTALIA_BACKLIGHT_DEVICE` (mesma sintaxe), para outputs sem `backlight_device`;
   3. automático: `/sys/class/leds/lcd-backlight`, só se nenhum `/sys/class/backlight` foi selecionado e o conector começa com `DSI`.
   Outputs com `backend = "none"` ou `"ddcutil"` são ignorados. `max_brightness <= 0` descarta o dispositivo.
3. O dispositivo LED usa `RuntimeBackend::Backlight`, então slider, OSD, IPC `brightness-*`, `minimum_brightness` e
   brilho agendado funcionam sem outras mudanças. inotify observa `<led>/brightness`.
4. A escrita logind usa o subsistema do dispositivo: `"leds"` para LED, `"backlight"` como antes.
   Verificado no `systemd-logind` 257 da box: aceita só `backlight` ou `leds`. `71-seat.rules` marca `SUBSYSTEM=="leds"` com `seat`.
5. `brightness-list-backlight-devices` também lista LEDs como `/sys/class/leds/<nome>`.

Verificação: `git apply --check` e `patch -p1 --dry-run` passam limpos sobre `tagsrc/noctalia-v5.8.0` .
**Não compilado**: a box não tem as dependências de desenvolvimento do Noctalia (sdbus-c++, wayland, meson...). Compilar no CI.

Aplicar no CI, em `packaging/ci/build-noctalia.sh`, depois de `fetch noctalia`:

```sh
git -C "$WORK/noctalia" apply --verbose "$ROOT/patches/noctalia/0001-brightness-led-fallback.patch"
```

Copiar `patches/` para a raiz do repo. Se `custom_ref=main` mudar o arquivo, o `git apply` falha e o build para: é o comportamento desejado.

Config (`configs/noctalia/config.mobile.toml`):

```toml
[brightness.monitor.DSI-1]
backend = "backlight"
backlight_device = "/sys/class/leds/lcd-backlight"
```

### Permissões: `udev/90-rodin-backlight.rules`

- Instalar em `/etc/udev/rules.d/`, `udevadm control --reload-rules`, `udevadm trigger --subsystem-match=leds --action=add`.
- Dá grupo `video` e `g+w` ao atributo `brightness`. Usuário precisa estar em `video`.
- Com logind e sessão no seat, a escrita vai pelo logind (privilegiada) e a regra não é necessária. A regra cobre a escrita direta de fallback e o `brightnessctl`.
- Não verificada com `udevadm verify` (sem udev na box) nem no aparelho.

### Alternativa sem recompilar

- `brightnessctl -d lcd-backlight set 50%` (brightnessctl 0.5.1 no ALARM, detecta classe `leds`) controla o LED pela CLI,
  mas **não** faz o slider/OSD nativo do Noctalia enxergar o dispositivo.
- Plugin: um plugin pode escrever sysfs (`noctalia.writeFile`) ou chamar `brightnessctl`, mas não substitui o controle nativo
  do control center/OSD. Serve como paliativo com botões próprios.
- Symlink `/sys/class/backlight/lcd-backlight` não é criável pelo userspace (sysfs).
- Conclusão: o patch nativo é o caminho padrão.

## 2. `notoxus/media-island`

- Versão `1.0.2`, `license = "MIT"`, `plugin_api = 43`, `dependencies = ["busctl"]`.
- Arquivos: `plugin.toml`, `service.luau`, `bar.luau`, `panel.luau`, `visualizer.luau`, `README.md`, `thumbnail.webp`, `translations/en.json`.
  `visualizer.luau` chama `layer.render`, mas não há `[[layer]]` no `plugin.toml` 1.0.2 baixado: arquivo não referenciado, mantido verbatim.
- Entradas: `[[service]] media-state`, `[[widget]] now-playing`, `[[panel]] island`.
- Cópia verbatim em `plugins/noctalia/media-island/` (sha256 de `plugin.toml` `2de40d9d…b940a`). Não há arquivo LICENSE separado; a licença está declarada no manifest.

### Por que os 2 avisos aparecem

`config validate` monta um registry próprio (`config_validate.cpp:834`) com `applyPluginSourcesToRegistry`, que só carrega ids em
`[plugins].enabled`. A config mobile atual não tem `enabled`, e o plugin não está no diretório de dados. Resultado esperado:
`widget.media_island: unrecognized widget type "notoxus/media-island:now-playing"` e
`plugin_settings.notoxus/media-island: no loaded plugin with this id`.

Os dois precisam ser resolvidos juntos:
1. arquivos em `$NOCTALIA_DATA_HOME/noctalia/plugins/<dir>/plugin.toml` (ou `$XDG_DATA_HOME/noctalia/plugins/`, ou `~/.local/share/noctalia/plugins/`);
   o registry varre só subdiretórios diretos, e o id vem do manifest;
2. `[plugins] enabled = ["notoxus/media-island", ...]`.

### Passos no repo

```sh
mkdir -p plugins/noctalia patches/noctalia udev
cp -a <mobile-features>/plugins/noctalia/media-island plugins/noctalia/
cp -a <mobile-features>/plugins/rodin-dynamic-island plugins/noctalia/dynamic-island
cp <mobile-features>/packaging/bundle-noctalia-plugins.sh packaging/
cp <mobile-features>/patches/noctalia/0001-brightness-led-fallback.patch patches/noctalia/
cp <mobile-features>/udev/90-rodin-backlight.rules udev/
cp <mobile-features>/configs/noctalia/config.mobile.toml configs/noctalia/config.mobile.toml
```

No passo `Validar config mobile com o binário compilado` de `.github/workflows/build-noctalia.yml`:

```sh
packaging/bundle-noctalia-plugins.sh "$RUNNER_TEMP/noctalia-data"
NOCTALIA_DATA_HOME="$RUNNER_TEMP/noctalia-data" \
  work/stage/usr/bin/noctalia config validate configs/noctalia/config.mobile.toml
```

`NOCTALIA_DATA_HOME` é o override de `dataDir()` (`lib/util/file_utils.h:407`, sufixo `DATA_HOME`).
Opcional: `bundle-noctalia-plugins.sh --stage work/stage` antes de `package noctalia` coloca os plugins em
`usr/share/rodin-mobile-shell/noctalia-plugins` dentro do tarball.

No aparelho, instalar em `~/.local/share/noctalia/plugins/` do usuário da sessão.

## 3. Dynamic Island

Ver `plugins/rodin-dynamic-island/README.md`. Habilitar com `"rodin/dynamic-island"` em `[plugins].enabled`.
Se ficar junto com o media-island no centro da barra, decidir em runtime se os dois coexistem (a ilha fica em overlay acima da barra).

## 4. Ordem sugerida

1. Copiar patch, plugins, script, udev e config.
2. Rodar `build-noctalia.yml` (pinned) e conferir `config validate` sem os 2 avisos.
3. Rodar canary `custom_ref=main` para ver se o patch ainda aplica.
4. No aparelho (só com OK do Deivison): instalar, medir `noctalia msg brightness-list-backlight-devices`, slider, e posição da ilha.

## Pendências de validação

- Compilação do patch (CI aarch64).
- `config validate` real com plugins instalados e habilitados.
- Runtime no rodin: brilho via logind `leds`, permissões, geometria da ilha, toques.
