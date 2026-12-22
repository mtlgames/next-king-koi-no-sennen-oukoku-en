-- Overlay-aware text coverage hook for Next King: Koi no Sennen Oukoku (PS1, SLPS-00858)
-- Requires --debugger on upstream PCSX-Redux.
-- Hooks 0x80028a50(ctx, str) and logs "TEXT <tagged_hex>" matching build/strings.tsv:
--   tag = 0x80 (SLPS_008.58), 0x81..0x96 (MOD/*.BIN in extract.TARGETS order)
--
--   emu.py build/next-king_en.cue --out work/qa/cover/gmain --debugger \
--     --script tools/debug/warp.lua --script tools/debug/textcover.lua \
--     --var "SCENE='gmain'" --frames 3600 --mash 60 --mash-key circle

local function u32(a)
  local m = PCSX.getMemPtr()
  local o = a % 0x200000
  return m[o] + m[o + 1] * 256 + m[o + 2] * 65536 + m[o + 3] * 16777216
end

local SLOT1 = {
  { tag = 0x81, base = 0x800a3000, finish = 0x800c9350, sig_a = 0x800a7458, w0 = 0x27bdffe0, w1 = 0x10400007, w2 = 0xafbf0018 },
  { tag = 0x82, base = 0x800a3000, finish = 0x800bb5d8, sig_a = 0x800a5d50, w0 = 0x27bdffe0, w1 = 0xafbf001c, w2 = 0xafb20018 },
  { tag = 0x83, base = 0x800b6000, finish = 0x800b6de4, sig_a = 0x800b6830, w0 = 0x27bdffe8, w1 = 0xafbf0010, w2 = 0x0c02da43 },
}

local SLOT2 = {
  { tag = 0x84, base = 0x800ca000, finish = 0x800d59d4, sig_a = 0x800cc92c, w0 = 0x27bdffe8, w1 = 0x3c04800d, w2 = 0x2484a000 },
  { tag = 0x85, base = 0x800ca000, finish = 0x80103ca4, sig_a = 0x800e2e08, w0 = 0x27bdffe8, w1 = 0xafbf0010, w2 = 0x340400d8 },
  { tag = 0x86, base = 0x800ca000, finish = 0x800e6fe0, sig_a = 0x800d0c9c, w0 = 0x27bdffe8, w1 = 0xafbf0010, w2 = 0x340400d8 },
  { tag = 0x87, base = 0x800ca000, finish = 0x800cf17c, sig_a = 0x800cab44, w0 = 0x27bdffe0, w1 = 0xafb20018, w2 = 0x34120001 },
  { tag = 0x88, base = 0x800ca000, finish = 0x800cda28, sig_a = 0x800cabe4, w0 = 0x00002021, w1 = 0x3c03800d, w2 = 0x2463d32c },
  { tag = 0x89, base = 0x800ca000, finish = 0x800e1808, sig_a = 0x800d2990, w0 = 0x27bdffe8, w1 = 0xafbf0010, w2 = 0x3c04800d },
  { tag = 0x8a, base = 0x800ca000, finish = 0x800cc514, sig_a = 0x800cac24, w0 = 0x27bdffc0, w1 = 0xafb00018, w2 = 0x00808021 },
  { tag = 0x8b, base = 0x800ca000, finish = 0x800d5d10, sig_a = 0x800cd2d8, w0 = 0x27bdffe8, w1 = 0xafbf0010, w2 = 0x0c007b36 },
}

local SLOT3 = {
  { tag = 0x8c, base = 0x800e7000, finish = 0x800e9dac, sig_a = 0x800e77fc, w0 = 0x27bdffe8, w1 = 0xafbf0010, w2 = 0x0c00df3f },
  { tag = 0x8d, base = 0x800e7000, finish = 0x80101960, sig_a = 0x800ea98c, w0 = 0x27bdffe8, w1 = 0xafbf0010, w2 = 0x0c007175 },
  { tag = 0x8e, base = 0x800e7000, finish = 0x800eaec8, sig_a = 0x800e7b38, w0 = 0x8c820010, w1 = 0x00000000, w2 = 0x8c420000 },
  { tag = 0x8f, base = 0x800e7000, finish = 0x800ecd4c, sig_a = 0x800e845c, w0 = 0x03e00008, w1 = 0x00000000, w2 = 0x8c820010 },
  { tag = 0x90, base = 0x800e7000, finish = 0x800efb28, sig_a = 0x800e9678, w0 = 0x27bdffe8, w1 = 0x34050190, w2 = 0x34020001 },
  { tag = 0x91, base = 0x800e7000, finish = 0x800ed270, sig_a = 0x800e8574, w0 = 0x27bdffe8, w1 = 0xafbf0010, w2 = 0x0c034c59 },
  { tag = 0x92, base = 0x800e7000, finish = 0x800ecf14, sig_a = 0x800e88f4, w0 = 0x27bdffe8, w1 = 0xafb00010, w2 = 0x00808021 },
  { tag = 0x93, base = 0x800e7000, finish = 0x800eafe8, sig_a = 0x800e7bfc, w0 = 0x03e00008, w1 = 0x00000000, w2 = 0x27bdffe8 },
  { tag = 0x94, base = 0x800e7000, finish = 0x800e9de8, sig_a = 0x800e7928, w0 = 0x27bdffe8, w1 = 0x00002821, w2 = 0x00003021 },
  { tag = 0x95, base = 0x800e7000, finish = 0x800eb18c, sig_a = 0x800e7904, w0 = 0x27bdffe0, w1 = 0xafb10014, w2 = 0x00008821 },
  { tag = 0x96, base = 0x800e7000, finish = 0x800eb810, sig_a = 0x800e7fe8, w0 = 0x27bdffe8, w1 = 0x34020001, w2 = 0x3c038006 },
}

local function match_slot(tbl)
  for i = 1, #tbl do
    local o = tbl[i]
    if u32(o.sig_a) == o.w0 and u32(o.sig_a + 4) == o.w1 and u32(o.sig_a + 8) == o.w2 then
      return o
    end
  end
  return nil
end

local function tag_addr(a)
  if a >= 0x80010000 and a < 0x80067000 then
    return 0x80000000 + (a % 0x1000000)
  end
  if a >= 0x800a3000 and a < 0x800ca000 then
    local o = match_slot(SLOT1)
    if o and a >= o.base and a < o.finish then
      return o.tag * 0x1000000 + (a % 0x1000000)
    end
  end
  if a >= 0x800ca000 and a < 0x80120000 then
    -- Check Slot 2 first because GMAIN extends past 0x800e7000 when Slot 3 is unused.
    local o2 = match_slot(SLOT2)
    if o2 and o2.tag == 0x85 and a < o2.finish then
      return o2.tag * 0x1000000 + (a % 0x1000000)
    end
    if a >= 0x800e7000 then
      local o3 = match_slot(SLOT3)
      if o3 and a >= o3.base and a < o3.finish then
        return o3.tag * 0x1000000 + (a % 0x1000000)
      end
    end
    if o2 and a >= o2.base and a < o2.finish then
      return o2.tag * 0x1000000 + (a % 0x1000000)
    end
  end
  return nil
end

local seen = {}
L.on_exec(0x80028a50, function()
  local a = PCSX.getRegisters().GPR.n.a1
  local key = tag_addr(a)
  if key and not seen[key] then
    seen[key] = true
    L.log(string.format("TEXT %08x", key))
  end
end)
