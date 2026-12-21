-- String viewer for Next King: Koi no Sennen Oukoku (PS1, SLPS-00858)
-- Hooks text engine entry 0x80028a50(ctx, str) (requires --debugger on upstream PCSX-Redux).
-- Each time the game opens a dialogue/text box, swaps $a1 (str) to the next requested RAM address,
-- logs "TEXT <hex addr>" for textcover.py, waits STR_HOLD frames (default 25) for rendering, then
-- captures a screenshot.
--
--   python -X utf8 tools/sk.py emu.py build/next-king_en.cue --out work/qa/strview --debugger \
--     --script tools/debug/warp.lua --script tools/debug/strview.lua \
--     --var "SCENE='test2'" --var "STR_LIST={0x800ca0c8, 0x800ca488}" --frames 2000 --mash 60 --mash-key circle
--
-- When STR_LIST is omitted, operates in passive draw-log mode (logs every string passed to 0x80028a50).

local TEXT_DRAW_PC = 0x80028a50
local list = STR_LIST or {}
local hold = STR_HOLD or 15
local idx = 1
local queue = {}
local seen = {}

local function read_cstr(a, maxlen)
  local m = PCSX.getMemPtr()
  local o = a % 0x200000
  local t = {}
  for i = 0, (maxlen or 64) - 1 do
    local b = m[(o + i) % 0x200000]
    if b == 0 then break end
    t[#t + 1] = string.format("%02x", b)
  end
  return table.concat(t)
end

L.on_exec(TEXT_DRAW_PC, function()
  local regs = PCSX.getRegisters()
  local orig = regs.GPR.n.a1
  if #list > 0 then
    if idx <= #list then
      local target = list[idx]
      regs.GPR.n.a1 = target
      L.log(string.format("TEXT %08x (orig=%08x idx=%d/%d)", target, orig, idx, #list))
      queue[#queue + 1] = { name = string.format("str_%04d_%08x.png", idx, target), wait = hold, finish = (idx == #list) }
      idx = idx + 1
    end
  else
    -- Passive logging mode for textcover.py
    if orig >= 0x80010000 and orig < 0x80200000 and not seen[orig] then
      seen[orig] = true
      L.log(string.format("TEXT %08x %s", orig, read_cstr(orig, 32)))
    end
  end
end)

L.on_frame(function()
  if #queue == 0 then return end
  local next_q = {}
  local should_stop = false
  for i = 1, #queue do
    local item = queue[i]
    item.wait = item.wait - 1
    if item.wait <= 0 then
      L.shot(item.name)
      if item.finish then should_stop = true end
    else
      next_q[#next_q + 1] = item
    end
  end
  queue = next_q
  if should_stop then
    L.log(string.format("STRVIEW_DONE %d", #list))
    L.stop()
  end
end)
