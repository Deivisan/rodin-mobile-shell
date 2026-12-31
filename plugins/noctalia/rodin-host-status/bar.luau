-- Optional, never enabled by default. No shell interpolation, writes or USB callbacks.
local argv = {"/usr/bin/python3", "-E", "-s", "-B",
              "/usr/share/rodin-host-capabilities/export.py", "--only", "power.battery_level", "--cards"}
local serial = 0
local function unavailable()
  barWidget.setGlyph("battery")
  barWidget.setText("—")
end
function update()
  serial = serial + 1
  local token, began = serial, noctalia.nowMs()
  local ok = noctalia.runAsync(argv, function(r)
    if token ~= serial then return end
    if r.timedOut or r.exitCode ~= 0 or type(r.stdout) ~= "string" or #r.stdout > 8192
        or noctalia.nowMs() - began > 2500 then unavailable(); return end
    local parsed, data = pcall(noctalia.json.decode, r.stdout)
    if parsed and type(data) == "table" and data.schema == "org.rodin.host-capabilities/1"
        and data.scope == "host-readonly" and type(data.items) == "table" then
      for _, item in ipairs(data.items) do
        if item.id == "power.battery_level" then barWidget.setText(item.text); return end
      end
    end
    unavailable()
  end, 2000)
  if not ok then unavailable() end
end
unavailable()
noctalia.setUpdateInterval(10000)
update()
