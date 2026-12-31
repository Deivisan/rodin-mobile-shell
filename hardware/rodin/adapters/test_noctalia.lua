-- Offline host API fixture, no Noctalia session, commands or device access.
local callback, text, serial, timeMs = nil, nil, 0, 0
local valid = {view="cards",schema="org.rodin.host-capabilities/1",scope="host-readonly",
               items={{id="power.battery_level",text="79%"}}}
barWidget = {setGlyph=function(g) assert(g=="battery") end,setText=function(s) text=s end}
noctalia = {
  nowMs=function() return timeMs end,
  setUpdateInterval=function(i) assert(i<15000) end,
  runAsync=function(argv, cb, timeout)
    assert(argv[#argv]=="--cards" and timeout==2000);callback=cb;return true end,
  json={decode=function(s) if s=="BAD" then error("malformed") end return valid end}
}
dofile(arg[1]);assert(text=="—")
local old=callback
callback({exitCode=0,stdout="valid"});assert(text=="79%")
update();callback({exitCode=1,stdout=""});assert(text=="—")
old({exitCode=0,stdout="valid"});assert(text=="—")
update();callback({exitCode=0,stdout="BAD"});assert(text=="—")
update();timeMs=timeMs+3000;callback({exitCode=0,stdout="valid"});assert(text=="—")
update();callback({exitCode=0,stdout="valid"});assert(text=="79%")
noctalia.runAsync=function() return false end
update();assert(text=="—")
print("Noctalia mock: positive, error, stale callback, invalid JSON, delayed and denied spawn PASS")
