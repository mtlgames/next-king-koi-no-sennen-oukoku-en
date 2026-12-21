-- Log every string the game draws with the window it goes into (needs --debugger).
--   DRAW <caller> <string address> <ctx> x y w h  (pixels: window size from the text context)  cx cy (cursor, 4 px units)
--   WIN <caller> x y w h                          (a window being created, 0x800246ec / 0x800240f8)
-- tools/boxlog.py turns DRAW lines into string ids. SHOT_NEW=1 also takes a screenshot a while after each new caller.
local function u32(a)
  local m, o = PCSX.getMemPtr(), a % 0x200000
  return m[o] + m[o + 1] * 256 + m[o + 2] * 65536 + m[o + 3] * 16777216
end
local function u16(a) return u32(a) % 65536 end
local seen, shots = {}, {}

-- The callers the game reaches the renderer through, outermost first
local function caller(sp, ra)
  if ra == 0x80028cd8 then
    ra = u32(sp + 0x10)
    if ra == 0x80028cb4 or ra == 0x80028d44 then ra = u32(sp + 0x28) end
  end
  return ra
end

local frame = 0
L.on_exec(0x80028a50, function()
  local r = PCSX.getRegisters().GPR.n
  local ctx, str = r.a0, r.a1
  local ra = caller(r.sp, r.ra)
  local c = u32(ctx + 4)
  local w, h = u16(ctx + 0xa) * 4, u16(ctx + 0xc) * 4
  local line = string.format("DRAW %08x %08x %08x %d %d %d %d %d %d", ra, str, ctx, u16(ctx + 6), u16(ctx + 8), w, h,
    c % 256, math.floor(c / 256) % 256)
  if not seen[line] then
    seen[line] = true
    L.log(line .. " f" .. frame)
    local k = string.format("%08x_%dx%d", ra, w, h)
    if SHOT_NEW and not seen[k] then
      seen[k] = true
      shots[#shots + 1] = { name = "c_" .. k .. ".png", at = frame + (SHOT_WAIT or 60) }
    end
  end
end)
for _, a in ipairs({ 0x800246ec, 0x800240f8 }) do
  L.on_exec(a, function()
    local r = PCSX.getRegisters().GPR.n
    local line = string.format("WIN %08x %d %d %d %d", r.ra, r.a0 % 65536, r.a1 % 65536, r.a2 % 65536, r.a3 % 65536)
    if not seen[line] then seen[line] = true; L.log(line .. " f" .. frame) end
  end)
end
L.on_frame(function(n)
  frame = n
  for i = #shots, 1, -1 do
    if n >= shots[i].at then L.shot(shots[i].name); table.remove(shots, i) end
  end
end)
