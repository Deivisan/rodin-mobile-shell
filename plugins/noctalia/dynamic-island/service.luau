--!nonstrict
-- rodin/dynamic-island — serviço headless.
-- Observa o player MPRIS ativo via noctalia.mediaPlayer() (plugin API 51), publica o snapshot em
-- noctalia.state e decide o modo da ilha: "collapsed" | "preview" | "expanded" | "compact".
-- A layer (layer.luau) só desenha e envia intenções de volta por noctalia.state.

local MODE_KEY = "island-mode"
local MEDIA_KEY = "island-media"
local COMPACT_KEY = "island-compact"
local COMMAND_KEY = "island-command"

local MEDIA_ACTIONS = {
  toggle = "toggle",
  next = "next",
  previous = "previous",
  play = "play",
  pause = "pause",
}

local mode = "collapsed"
local collapseAtMs = 0
local compact = nil -- { text = string, glyph = string, untilMs = number }
local lastTrackKey = nil
local lastPlaying = false
local observed = false
local publishedMediaKey = ""
local commandSerial = 0
local lastCommandNonce = nil
local ipcSerial = 0

local function nowMs()
  return noctalia.nowMs()
end

local function cfgNumber(key, fallback)
  local v = tonumber(noctalia.getConfig(key))
  if v == nil then
    return fallback
  end
  return v
end

local function setMode(nextMode, holdMs)
  mode = nextMode
  if holdMs ~= nil and holdMs > 0 then
    collapseAtMs = nowMs() + holdMs
  else
    collapseAtMs = 0
  end
  noctalia.state.set(MODE_KEY, { mode = mode, serial = commandSerial })
end

local function artistsText(artists)
  if type(artists) == "table" then
    return table.concat(artists, ", ")
  end
  if type(artists) == "string" then
    return artists
  end
  return ""
end

-- ui.image só lê arquivos locais; aceitamos apenas artUrl file:// (sem download HTTP aqui).
local function artPathFromUrl(url)
  if type(url) ~= "string" or string.sub(url, 1, 7) ~= "file://" then
    return ""
  end
  local path = noctalia.string.urlDecode(string.sub(url, 8))
  if noctalia.fileExists(path) then
    return path
  end
  return ""
end

local function publishMedia(snapshot)
  local key = "none"
  if snapshot ~= nil then
    key = table.concat({
      snapshot.trackKey,
      snapshot.status,
      snapshot.title,
      snapshot.artist,
      snapshot.artPath,
      tostring(math.floor(snapshot.positionMs / 1000)),
      tostring(math.floor(snapshot.lengthMs / 1000)),
    }, "\31")
  end
  if key == publishedMediaKey then
    return
  end
  publishedMediaKey = key
  noctalia.state.set(MEDIA_KEY, snapshot or false)
end

local function pollMedia()
  local player = noctalia.mediaPlayer()
  if player == nil then
    publishMedia(nil)
    lastPlaying = false
    lastTrackKey = nil
    observed = true
    return
  end

  local artist = artistsText(player.artists)
  local title = tostring(player.title or "")
  local status = tostring(player.status or "")
  local playing = status == "Playing"
  local trackKey = table.concat({
    tostring(player.busName or ""),
    tostring(player.trackId or ""),
    title,
    artist,
    tostring(player.album or ""),
  }, "\31")

  publishMedia({
    trackKey = trackKey,
    title = title,
    artist = artist,
    album = tostring(player.album or ""),
    status = status,
    playing = playing,
    positionMs = tonumber(player.positionMs) or 0,
    lengthMs = tonumber(player.lengthMs) or 0,
    artPath = artPathFromUrl(player.artUrl),
  })

  local changed = observed and playing and ((not lastPlaying) or trackKey ~= lastTrackKey)
  lastPlaying = playing
  lastTrackKey = trackKey
  observed = true

  if changed and noctalia.getConfig("auto_expand") ~= false and mode ~= "expanded" then
    setMode("preview", cfgNumber("preview_seconds", 4) * 1000)
  end
end

local function runMedia(action)
  local verb = MEDIA_ACTIONS[action]
  if verb == nil then
    return
  end
  -- IPC nativo do Noctalia v5.8.0: noctalia msg media <next|previous|toggle|play|pause|...>
  noctalia.runAsync({ "noctalia", "msg", "media", verb })
end

local function setCompact(text, glyph, seconds)
  if text == nil or text == "" then
    compact = nil
  else
    local untilMs = 0
    if seconds ~= nil and seconds > 0 then
      untilMs = nowMs() + seconds * 1000
    end
    compact = { text = text, glyph = glyph or "", untilMs = untilMs }
  end
  noctalia.state.set(COMPACT_KEY, compact or false)
  if compact ~= nil and mode ~= "expanded" then
    setMode("compact")
  elseif compact == nil and mode == "compact" then
    setMode("collapsed")
  end
end

local function handleCommand(cmd)
  -- Deduplica só entregas repetidas do mesmo nonce; a layer pode recarregar e reiniciar
  -- seu contador, então não exigimos nonce crescente.
  if type(cmd) ~= "table" or cmd.nonce == lastCommandNonce then
    return
  end
  lastCommandNonce = cmd.nonce
  local action = cmd.action
  if action == "tap" then
    if mode == "expanded" then
      setMode("collapsed")
    else
      setMode("expanded", cfgNumber("expanded_seconds", 8) * 1000)
    end
  elseif action == "expand" then
    setMode("expanded", cfgNumber("expanded_seconds", 8) * 1000)
  elseif action == "collapse" then
    setMode("collapsed")
  elseif action == "activity" then
    -- interação com botões: renova o tempo expandido
    if mode == "expanded" then
      collapseAtMs = nowMs() + cfgNumber("expanded_seconds", 8) * 1000
    end
  else
    runMedia(action)
    if mode == "expanded" then
      collapseAtMs = nowMs() + cfgNumber("expanded_seconds", 8) * 1000
    end
  end
end

noctalia.state.watch(COMMAND_KEY, handleCommand)

-- Estado inicial publicado antes de a layer aparecer.
noctalia.state.set(MODE_KEY, { mode = mode, serial = 0 })
noctalia.state.set(COMPACT_KEY, false)
noctalia.layer.show("island")

function update()
  noctalia.setUpdateInterval(500)
  pollMedia()

  local now = nowMs()
  if compact ~= nil and compact.untilMs > 0 and now >= compact.untilMs then
    setCompact(nil)
  end
  if (mode == "preview" or mode == "expanded") and collapseAtMs > 0 and now >= collapseAtMs then
    if compact ~= nil then
      setMode("compact")
    else
      setMode("collapsed")
    end
  end
end

-- IPC: noctalia msg plugin rodin/dynamic-island:island-state all <evento> [payload]
--   expand | collapse | toggle | tap | next | previous | play | pause
--   compact <texto>            (fica até "clear")
--   compact-for <seg> <texto>  (some após <seg> segundos)
--   clear                      (remove o modo compacto)
function onIpc(event, payload)
  payload = payload or ""
  ipcSerial += 1
  if event == "expand" or event == "collapse" or event == "tap" then
    handleCommand({ action = event, nonce = "ipc:" .. tostring(noctalia.nowMs()) .. ":" .. tostring(ipcSerial) })
  elseif event == "toggle" and payload == "" then
    -- "toggle" sem payload alterna a ilha; para play/pause de mídia use "playpause".
    handleCommand({ action = "tap", nonce = "ipc:" .. tostring(noctalia.nowMs()) .. ":" .. tostring(ipcSerial) })
  elseif event == "playpause" then
    runMedia("toggle")
  elseif MEDIA_ACTIONS[event] ~= nil then
    runMedia(event)
  elseif event == "compact" then
    setCompact(payload, "clock", nil)
  elseif event == "compact-for" then
    local secs, text = string.match(payload, "^(%d+)%s*(.*)$")
    setCompact(text ~= "" and text or payload, "clock", tonumber(secs))
  elseif event == "clear" then
    setCompact(nil)
  else
    noctalia.log("rodin/dynamic-island: evento IPC desconhecido '" .. tostring(event) .. "'")
  end
end

function onConfigChanged()
  -- settings são lidos a cada uso; nada a recalcular aqui.
end
