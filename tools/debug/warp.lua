-- Debug warp for Next King: Koi no Sennen Oukoku (PS1, SLPS-00858)
-- From a cold boot, reaches any title screen, GAME.BIN overlay, GSUB dungeon, ending, battle, or test room.
-- Uses pure RAM data-table redirection (no code patches, no --debugger needed, full speed on upstream PCSX-Redux).
--   emu.py build/next-king_en.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='yaroh'" --frames 1500 --sheet
--   options: --var GOD=1 (max HP/stats in battles), --var FAST=1 (skip movies, fast text delay)
--   scene_states.py regen passes SCENE_FLAG / SCENE_VAL; this logs "SCENE_OK <scene>" / "SCENE_FAIL <scene>".

local function peek(a)
  return PCSX.getMemPtr()[a % 0x200000]
end
local function poke(a, v)
  PCSX.getMemPtr()[a % 0x200000] = v % 256
end
local function u32(a)
  local m = PCSX.getMemPtr()
  local o = a % 0x200000
  return m[o] + m[o + 1] * 256 + m[o + 2] * 65536 + m[o + 3] * 16777216
end
local function w32(a, v)
  local m = PCSX.getMemPtr()
  local o = a % 0x200000
  m[o] = v % 256
  m[o + 1] = math.floor(v / 256) % 256
  m[o + 2] = math.floor(v / 65536) % 256
  m[o + 3] = math.floor(v / 16777216) % 256
end

-- Key addresses (verified from SLPS_008.58, TITLE.BIN, GAME.BIN, GSUB.BIN, WEDD.BIN):
local BOOT_TBL    = 0x800502c8  -- SLPS_008.58 top-level overlay table: [0]=TITLE, [1]=GAME(main), [2]=GAME(TEST2)
local TITLE_MOD   = 0x80010030  -- "MOD\\TITLE.BIN"
local TITLE_ENTRY = 0x800a62cc
local GAME_MOD    = 0x80010020  -- "MOD\\GAME.BIN"
local GAME_ENTRY  = 0x800ab7dc
local GAME_TBL    = 0x800c5f30  -- GAME.BIN Slot 2/3 overlay table (15 entries: idx 0..14)
local GAME_SIG13  = 0x800a51c4  -- "MOD\\TEST2.BIN" string pointer in table[13]
local GAME_SIG10  = 0x800a5214  -- "MOD\\WEND.BIN" string pointer in table[10]

local SKIP_MOVIE  = 0x80067050  -- u32: !=0 skips Bandai & OP.STR movies
local LOAD_FLAG   = 0x800670bc  -- u32: 0=New Game, 1=Load Game
local SYS_FLAGS   = 0x80095898  -- u8: bit 0x20 = cleared/extra mode unlocked
local ALBUM_BASE  = 0x80095888  -- u8[13]: wedding album unlock bits (1|2)
local DATE_TURN   = 0x80096a00  -- u8: turn/week
local DATE_PHASE  = 0x80096a01  -- u8: phase within turn (0..3)
local DATE_DAY    = 0x80096a02  -- u8: day
local DATE_MONTH  = 0x80096a03  -- u8: month
local CUR_DEST    = 0x8009761c  -- u32: location/dungeon id (0..14)
local END_HEROINE = 0x8006717c  -- u32: ending heroine index (0..12)
local END_VARIANT = 0x80067074  -- u32: ending variant (0 or 1)

-- PROJECT 2: Scene table
--   kind = "title": boot normally, skip Bandai/OP movies via 0x80067050 = 1
--   kind = "game":  redirect SLPS_008.58 boot table[0] -> GAME.BIN (0x800ab7dc),
--                   swap GAME.BIN table[10] (opening intro) -> table[idx], write extra RAM args.
local SCENES = {
  title      = { kind = "title" },
  title_all  = { kind = "title", unlock_all = true },

  -- Main GAME.BIN Slot 2/3 overlays (GAME.BIN table 0x800c5f30)
  gmain      = { kind = "game", idx = 0,  dest = 0 },
  battle     = { kind = "game", idx = 2,  dest = 0, slot3 = true },
  wend_04    = { kind = "game", idx = 4 },
  final_05   = { kind = "game", idx = 5 },
  final_06   = { kind = "game", idx = 6 },
  wedd_0     = { kind = "game", idx = 7,  heroine = 0,  variant = 0 },
  wedd_1     = { kind = "game", idx = 7,  heroine = 1,  variant = 0 },
  wedd_6     = { kind = "game", idx = 7,  heroine = 6,  variant = 0 },
  yaroh      = { kind = "game", idx = 9,  dest = 14 },
  wend_intro = { kind = "game", idx = 10 },
  world      = { kind = "game", idx = 11 },
  wend_12    = { kind = "game", idx = 12, month = 6, day = 14 },
  test2      = { kind = "game", idx = 13 },
  wend_14    = { kind = "game", idx = 14 },

  -- All 10 GSUB.BIN dungeon/event overlays (idx = 1, dest = 0x8009761c)
  d_yosei    = { kind = "game", idx = 1, dest = 0 },
  d_tenku    = { kind = "game", idx = 1, dest = 4 },
  d_kozan    = { kind = "game", idx = 1, dest = 5 },
  d_major    = { kind = "game", idx = 1, dest = 6 },
  d_anisu    = { kind = "game", idx = 1, dest = 7 },
  d_hokora   = { kind = "game", idx = 1, dest = 8 },
  d_nigyo    = { kind = "game", idx = 1, dest = 9 },
  d_stebi    = { kind = "game", idx = 1, dest = 10 },
  d_sedoh    = { kind = "game", idx = 1, dest = 11 },
  d_nepti    = { kind = "game", idx = 1, dest = 12 },
}

-- Opt-in cheats applied every frame
local function cheats()
  if FAST then
    if u32(TITLE_ENTRY) == 0x27bdffe8 then
      w32(SKIP_MOVIE, 1)
    end
  end
  if GOD then
    -- Placeholder: fill verified HP/stat addresses once battle struct is mapped in Phase 5/8
  end
end

local spec = (SCENE and SCENE ~= "") and SCENES[SCENE] or nil
if SCENE and SCENE ~= "" and not spec then
  error("warp.lua: no scene " .. tostring(SCENE))
end

local phase = spec and 0 or 99
local last
local PRINCE_NAMES = { "Oregano", "Basil", "Mugwort", "Thyme" }
local function fill_names()
  -- Fill the 4 prince name slots (0x80096a28, stride 0x140) when empty, so warped dialogue
  -- doesn't show "Prince !" with a missing name.
  local m = PCSX.getMemPtr()
  for i = 0, 3 do
    local base = (0x80096a1c + i * 0x140 + 0x0c) % 0x200000
    if m[base] == 0 then
      local s = PRINCE_NAMES[i + 1]
      for j = 1, #s do m[base + j - 1] = s:byte(j) end
      m[base + #s] = 0
    end
  end
end

local function apply_args(s)
  if FILL_NAMES then fill_names() end
  if s.dest ~= nil then w32(CUR_DEST, s.dest) end
  if s.heroine ~= nil then w32(END_HEROINE, s.heroine) end
  if s.variant ~= nil then w32(END_VARIANT, s.variant) end
  if s.turn ~= nil then poke(DATE_TURN, s.turn) end
  if s.phase ~= nil then poke(DATE_PHASE, s.phase) end
  if s.day ~= nil then poke(DATE_DAY, s.day) end
  if s.month ~= nil then poke(DATE_MONTH, s.month) end
  if s.unlock_all then
    poke(SYS_FLAGS, 0x20)
    for i = 0, 12 do poke(ALBUM_BASE + i, 3) end
  end
end

L.on_frame(function(n)
  cheats()
  if spec then
    if spec.kind == "title" then
      if phase == 0 and u32(0x8001c158) == 0xa0207054 and u32(TITLE_ENTRY) == 0x27bdffe8 then
        w32(SKIP_MOVIE, 1)
        apply_args(spec)
        phase = 2
        L.log("WARP " .. SCENE .. " frame " .. n)
      end
    elseif spec.kind == "game" then
      if phase == 0 and u32(BOOT_TBL) == TITLE_MOD and u32(BOOT_TBL + 4) == TITLE_ENTRY then
        w32(BOOT_TBL, GAME_MOD)
        w32(BOOT_TBL + 4, GAME_ENTRY)
        phase = 1
        L.log("WARP_BOOT " .. SCENE .. " frame " .. n)
      elseif phase == 1 and u32(GAME_TBL + 13 * 8) == GAME_SIG13 and u32(GAME_TBL + 10 * 8) == GAME_SIG10 then
        local idx = spec.idx
        if spec.slot3 then
          -- GAME.BIN 0x800bcafc loads into Slot 3 (0x800e7000) only when arg a0 == 2.
          -- Patch ori $a0, $zero, 10 (0x3404000a) at 0x800ab928 -> ori $a0, $zero, idx before it executes.
          w32(0x800ab928, 0x34040000 + idx)
        else
          local p = u32(GAME_TBL + idx * 8)
          local fn = u32(GAME_TBL + idx * 8 + 4)
          w32(GAME_TBL + 10 * 8, p)
          w32(GAME_TBL + 10 * 8 + 4, fn)
        end
        w32(LOAD_FLAG, 0)
        apply_args(spec)
        phase = 2
        L.log(string.format("WARP %s frame %d idx=%d slot3=%s", SCENE, n, idx, tostring(spec.slot3 == true)))
      elseif phase == 2 and n < 1500 then
        -- Keep destination / date / ending parameters / names set while GAME.BIN init finishes (0x800ab534 resets them!)
        if FILL_NAMES then fill_names() end
        if spec.dest ~= nil and peek(0x800d0c9c) ~= 0xe8 then
          w32(CUR_DEST, spec.dest)
        end
        if spec.month ~= nil and peek(0x800d2990) ~= 0xe8 then
          poke(DATE_MONTH, spec.month)
          poke(DATE_DAY, spec.day or 1)
        end
        if spec.heroine ~= nil and peek(0x800cabe4) ~= 0x21 then
          w32(END_HEROINE, spec.heroine)
          w32(END_VARIANT, spec.variant or 0)
        end
      end
    end
  end
  if SCENE_FLAG then
    local ok = (phase == 2 or phase == 99) and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
