-- Draw a given text in a window of a given size (needs --debugger and warp.lua with SCENE='test2').
--   BOX = {x, y, w, h}  TEXT = "hex bytes of the string"
-- The test room's first menu window takes the size, its text is replaced. tools/debug/boxshots.py drives this.
local AT = 0x800f0000 -- slot 3, empty in the test room
local sized, drawn = false, false
L.on_exec(0x800246ec, function()
  local r = PCSX.getRegisters().GPR.n
  if sized or r.ra < 0x800ca000 then return end
  sized = true
  r.a0, r.a1, r.a2, r.a3 = BOX[1], BOX[2], BOX[3], BOX[4]
end)
L.on_exec(0x80028a50, function()
  if not sized or drawn then return end
  drawn = true
  local m, i = PCSX.getMemPtr(), AT % 0x200000
  for h in TEXT:gmatch("%x%x") do
    m[i] = tonumber(h, 16)
    i = i + 1
  end
  m[i] = 0
  PCSX.getRegisters().GPR.n.a1 = AT
  L.log("BOX_DRAWN")
end)
