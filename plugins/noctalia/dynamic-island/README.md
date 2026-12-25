# Rodin Dynamic Island (`rodin/dynamic-island`)

Protótipo de Dynamic Island para o POCO X7 Pro (painel 1220×2712, furo frontal em
`x 571..649, y 0..102` px físicos), feito como plugin do **Noctalia v5.8.0** usando uma entrada
`[[layer]]` (layer-shell própria do plugin).

## Arquivos

| Arquivo | Função |
| --- | --- |
| `plugin.toml` | manifest: `plugin_api = 51`, settings, `[[service]] island-state`, `[[layer]] island` |
| `service.luau` | observa `noctalia.mediaPlayer()`, publica estado, controla modo e timeouts, trata IPC |
| `layer.luau` | desenha a pill (recolhida / prévia / expandida / compacta) e envia toques ao serviço |
| `translations/en.json`, `translations/pt-BR.json` | rótulos dos settings (`label_key` é obrigatório) |

## APIs usadas (todas conferidas no fonte `tagsrc/noctalia-v5.8.0` e em `noctalia.d.luau`)

- Layer: `[[layer]]` exige `plugin_api >= 36` (`plugin_manifest.cpp:838`). Chaves válidas (`plugin_layer_config.cpp` + `visible`):
  `layer`, `anchors`, `width`, `height`, `margins`, `exclusive_zone`, `keyboard`, `click_through`, `output`, `visible`.
  `[[layer.setting]]` não existe; settings são de plugin.
- Tamanho: `width = 0`/`height = 0` sem o par de âncoras opostas ⇒ a superfície assume o tamanho medido do conteúdo
  (`plugin_layer.cpp`: `requestedExtent`, `requestSize`). Só `top` ancorado ⇒ centralizada horizontalmente.
- `exclusive_zone = 0` não reserva espaço. `click_through = false`: a superfície recebe toque, mas como ela tem
  só o tamanho da pill, toques fora dela seguem para o que está embaixo. `click_through = true` daria região de
  input vazia (`layer_surface.cpp applyInputRegion`) e impediria o toque para expandir, por isso não é usado.
- `layer.render`, `layer.outputName`, `noctalia.layer.show/hide/configure`.
- `noctalia.mediaPlayer()` (API 51): `status`, `title`, `artists`, `album`, `artUrl`, `positionMs`, `lengthMs`, `trackId`, `busName`. Somente leitura.
- `noctalia.outputs()`: `scaleFactor` (escala efetiva, pode ser fracionária).
- `noctalia.state.set/get/watch` para comunicação serviço ⇄ layer (VMs isoladas).
- `noctalia.runAsync({ "noctalia", "msg", "media", <toggle|next|previous> })`: ações de mídia do IPC v5.8.0
  (`src/cli/schema_msg.h`, `kMsgMediaActionChoices`).
- `ui.row`, `ui.column`, `ui.box`, `ui.label`, `ui.glyph`, `ui.image`, `ui.progress`, `ui.button` com `onClick` por nome de função global.
- Glifos conferidos em `lib/assets/fonts/tabler.json`: `music`, `clock`, `player-play-filled`, `player-pause-filled`,
  `player-skip-back-filled`, `player-skip-forward-filled`.

## Comportamento

1. **Recolhida**: pill preta OLED (`#000000`) abraçando o furo. Altura = altura do furo em px lógicos
   (`102 / escala`); largura = largura do furo (`78 / escala`) + folga lateral. Com mídia tocando, mostra um glifo
   `music` pequeno à direita do furo.
2. **Prévia**: ao iniciar reprodução ou trocar de faixa (se `auto_expand`), expande por `preview_seconds`.
3. **Expandida**: toque na pill recolhida/compacta. Mostra capa (somente `artUrl` `file://`), título, artista,
   progresso e anterior / play-pause / próxima. Recolhe após `expanded_seconds`, renovado a cada interação.
   O toque para recolher fica na faixa superior (área do furo) e na linha de título, não no container inteiro,
   para não disputar o toque com os botões.
4. **Compacta** (timer/indicador rápido): via IPC, texto curto com glifo `clock`.

Escala: setting `scale` > 0 fixa (ex.: `2.0` ou `2.5`); `0` (padrão) usa `scaleFactor` do output da layer; fallback `2.5`.

| escala | largura lógica | furo lógico (l×a) | pill recolhida aprox. |
| --- | --- | --- | --- |
| 2.0 | 610 | 39 × 51 | ~85 × 51 |
| 2.5 | 488 | 31,2 × 40,8 | ~68 × 41 |

## IPC

```sh
noctalia msg plugin rodin/dynamic-island:island-state all expand
noctalia msg plugin rodin/dynamic-island:island-state all collapse
noctalia msg plugin rodin/dynamic-island:island-state all toggle          # alterna expandida/recolhida
noctalia msg plugin rodin/dynamic-island:island-state all compact "Timer 05:00"
noctalia msg plugin rodin/dynamic-island:island-state all compact-for 10 "Timer 05:00"
noctalia msg plugin rodin/dynamic-island:island-state all clear
noctalia msg plugin rodin/dynamic-island:island-state all playpause
noctalia msg plugin rodin/dynamic-island:island-state all next
noctalia msg plugin rodin/dynamic-island:island-state all previous
```

## Limitações explícitas (API de plugins da v5.8.0)

- **Notificações recebidas**: a API expõe só `noctalia.notify`/`notifyError` (enviar), não a lista de notificações do
  shell. Não há "ilha de notificação" automática; apps externos podem usar o IPC `compact`.
- **Bateria**: não há função de bateria na API de plugins (`noctalia.systemStats` cobre CPU/RAM/GPU/disco). Não usado.
- **Capa HTTP(S)**: o protótipo só mostra `file://`. `noctalia.download` existe e o media-island usa, mas ficou fora
  para manter o protótipo pequeno.
- **Timer nativo**: não há API de timer do shell exposta; o modo compacto é alimentado por IPC.
- Estado da layer não sobrevive a `hide` (runtime destruído); por isso a layer fica sempre visível e só muda de tamanho.
- Acima da barra: `overlay` fica acima de `top`. Lockscreen fica acima de todas as layers.

## Validação feita

- `luau-compile` (Luau oficial, release de 2026-12-18): `service.luau` e `layer.luau` compilam.
- `tomllib`: `plugin.toml` válido; `translations/*.json` válidos.
- `tests/check_api_symbols.py`: todos os símbolos `noctalia.*`/`layer.*`/`ui.*` e props usados existem nas definições
  oficiais e no fonte v5.8.0 (teste negativo com símbolo/prop falsos detecta o erro).

## Falta validar em runtime

- Posição/tamanho reais sobre o furo com escala 2.0 e 2.5 (inclui `accessibility.ui_scale`, que multiplica o conteúdo da layer).
- Se o toque nos botões de transporte não dispara também o `onClick` de containers.
- Se `noctalia msg media` funciona a partir do processo do plugin (mesmo usuário/sessão).
- Convivência com a barra superior (espessura 32 lógica) e com o widget `notoxus/media-island` no centro da barra.
