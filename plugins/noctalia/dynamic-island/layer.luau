--!nonstrict
-- rodin/dynamic-island — layer overlay centrada no topo, do tamanho da pill.
-- width/height = 0 e âncora só em "top": o layer-shell centraliza horizontalmente e a superfície
-- acompanha o tamanho do conteúdo (plugin_layer.cpp: requestedExtent usa o tamanho medido).
-- Como a superfície tem só o tamanho da pill, toques fora dela chegam ao app/barra abaixo.

local MODE_KEY = "island-mode"
local MEDIA_KEY = "island-media"
local COMPACT_KEY = "island-compact"
local COMMAND_KEY = "island-command"

-- Painel físico do POCO X7 Pro.
local PANEL_W_PX = 1220
local PANEL_H_PX = 2712

local modeState = noctalia.state.get(MODE_KEY)
local media = noctalia.state.get(MEDIA_KEY)
local compact = noctalia.state.get(COMPACT_KEY)
local commandSerial = 0

local function cfgNumber(key, fallback)
  local v = tonumber(noctalia.getConfig(key))
  if v == nil then
    return fallback
  end
  return v
end

local function mode()
  if type(modeState) == "table" and type(modeState.mode) == "string" then
    return modeState.mode
  end
  return "collapsed"
end

-- Escala efetiva: setting "scale" > 0, senão scaleFactor do output desta instância, senão 2.5.
local function effectiveScale()
  local configured = cfgNumber("scale", 0)
  if configured > 0 then
    return configured
  end
  local mine = layer.outputName()
  local outputs = noctalia.outputs()
  if type(outputs) == "table" then
    for _, out in ipairs(outputs) do
      if mine == nil or out.name == mine then
        local sf = tonumber(out.scaleFactor)
        if sf ~= nil and sf > 0 then
          return sf
        end
      end
    end
  end
  return 2.5
end

local function geometry()
  local scale = effectiveScale()
  local left = cfgNumber("cutout_left", 571)
  local right = cfgNumber("cutout_right", 649)
  local bottom = cfgNumber("cutout_bottom", 102)
  local holeW = math.max(0, right - left) / scale
  local holeH = math.max(0, bottom) / scale
  local logicalW = PANEL_W_PX / scale
  return {
    scale = scale,
    holeW = holeW,
    holeH = holeH,
    logicalW = logicalW,
    logicalH = PANEL_H_PX / scale,
  }
end

local function send(action)
  commandSerial += 1
  -- nonce único mesmo após hot reload da layer (estado local se perde no reload)
  noctalia.state.set(COMMAND_KEY, { action = action, nonce = tostring(noctalia.nowMs()) .. ":" .. tostring(commandSerial) })
end

function onPillTap()
  send("tap")
end

function onPrev()
  send("previous")
end

function onPlayPause()
  send("toggle")
end

function onNext()
  send("next")
end

local function mediaTable()
  if type(media) == "table" then
    return media
  end
  return nil
end

local function ellipsize(text, limit)
  if #text <= limit then
    return text
  end
  return string.sub(text, 1, math.max(1, limit - 1)) .. "…"
end

local function collapsedPill(g)
  local m = mediaTable()
  local h = math.max(g.holeH, 18)
  -- Pill preta OLED abraçando o furo: largura = furo + folga lateral.
  local w = g.holeW + 2 * math.max(10, h * 0.45)
  local children = {}
  if m ~= nil and m.playing then
    -- indicador discreto de reprodução à direita do furo
    table.insert(children, ui.glyph({ name = "music", size = math.max(8, h * 0.32), color = "primary" }))
  end
  return ui.row({
    key = "pill-collapsed",
    width = w,
    height = h,
    fill = "#000000",
    radius = h / 2,
    align = "center",
    justify = "end",
    paddingH = math.max(4, h * 0.18),
    onClick = "onPillTap",
  }, children)
end

local function compactPill(g)
  local text = ""
  local glyph = "clock"
  if type(compact) == "table" then
    text = tostring(compact.text or "")
    if type(compact.glyph) == "string" and compact.glyph ~= "" then
      glyph = compact.glyph
    end
  end
  local h = math.max(g.holeH, 22)
  local w = math.min(g.logicalW - 16, g.holeW + 2 * math.max(48, h * 1.6))
  return ui.row({
    key = "pill-compact",
    width = w,
    height = h,
    fill = "#000000",
    radius = h / 2,
    align = "center",
    justify = "space_between",
    paddingH = math.max(8, h * 0.3),
    gap = 6,
    onClick = "onPillTap",
  }, {
    ui.glyph({ name = glyph, size = math.max(10, h * 0.45), color = "primary" }),
    ui.label({ text = ellipsize(text, 18), fontSize = math.max(10, h * 0.38), color = "#ffffff", maxLines = 1 }),
  })
end

local function expandedPill(g)
  local m = mediaTable()
  local w = math.min(g.logicalW - 16, math.max(g.holeW + 180, g.logicalW * 0.78))
  -- A primeira linha fica na faixa do furo: conteúdo começa abaixo dele.
  local topPad = g.holeH + 4
  local title = "Nada tocando"
  local artist = ""
  local playing = false
  local progress = 0
  local artPath = ""
  if m ~= nil then
    title = m.title ~= "" and m.title or "Sem título"
    artist = m.artist or ""
    playing = m.playing == true
    if m.lengthMs ~= nil and m.lengthMs > 0 then
      progress = math.clamp((m.positionMs or 0) / m.lengthMs, 0, 1)
    end
    if noctalia.getConfig("show_artwork") ~= false and type(m.artPath) == "string" then
      artPath = m.artPath
    end
  end

  local artSize = 44
  local art
  if artPath ~= "" then
    art = ui.image({ path = artPath, width = artSize, height = artSize, radius = 10, fit = "cover" })
  else
    art = ui.row({
      width = artSize,
      height = artSize,
      radius = 10,
      fill = "surface_variant",
      align = "center",
      justify = "center",
    }, {
      ui.glyph({ name = "music", size = 22, color = "on_surface_variant" }),
    })
  end

  local controls = ui.row({ gap = 6, align = "center", justify = "center" }, {
    ui.button({ glyph = "player-skip-back-filled", variant = "ghost", controlSize = "sm", onClick = "onPrev", enabled = m ~= nil }),
    ui.button({
      glyph = playing and "player-pause-filled" or "player-play-filled",
      variant = "primary",
      controlSize = "sm",
      onClick = "onPlayPause",
      enabled = m ~= nil,
    }),
    ui.button({ glyph = "player-skip-forward-filled", variant = "ghost", controlSize = "sm", onClick = "onNext", enabled = m ~= nil }),
  })

  return ui.column({
    key = "pill-expanded",
    width = w,
    fill = "#000000",
    radius = 28,
    paddingH = 14,
    paddingV = 10,
    gap = 8,
    align = "stretch",
  }, {
    -- faixa do furo: tocar aqui recolhe (o container externo não tem onClick para não
    -- disputar o toque com os botões de transporte)
    ui.row({
      height = math.max(0, topPad - 10),
      align = "center",
      justify = "center",
      onClick = "onPillTap",
    }, {
      ui.box({ width = math.max(24, g.holeW), height = math.max(4, math.min(g.holeH, 6)), radius = 3, fill = "#ffffff40" }),
    }),
    ui.row({ gap = 10, align = "center", onClick = "onPillTap" }, {
      art,
      ui.column({ flexGrow = 1, gap = 2 }, {
        ui.label({ text = ellipsize(title, 28), fontSize = 14, fontWeight = "semibold", color = "#ffffff", maxLines = 1 }),
        ui.label({ text = ellipsize(artist, 32), fontSize = 12, color = "#ffffffb0", maxLines = 1 }),
      }),
    }),
    ui.progress({ progress = progress, height = 3, fill = "primary", track = "#ffffff30", radius = 2 }),
    controls,
  })
end

local function render()
  local g = geometry()
  local current = mode()
  local tree
  if current == "expanded" or current == "preview" then
    tree = expandedPill(g)
  elseif current == "compact" and type(compact) == "table" then
    tree = compactPill(g)
  else
    tree = collapsedPill(g)
  end
  -- Container transparente do tamanho do conteúdo; a pill é o único elemento pintado.
  layer.render(ui.column({ align = "center", justify = "start" }, { tree }))
end

noctalia.state.watch(MODE_KEY, function(value)
  modeState = value
  render()
end)

noctalia.state.watch(MEDIA_KEY, function(value)
  media = value
  render()
end)

noctalia.state.watch(COMPACT_KEY, function(value)
  compact = value
  render()
end)

function onConfigChanged()
  render()
end

render()
