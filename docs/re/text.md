# Text engine, encoding, control codes, fonts, and script ranges

All engine findings below are **verified** by disassembling `SLPS_008.58` and successfully decoding sample strings from
`MOD/GOPEN.BIN`, `MOD/GSUB.BIN`, and `MOD/GMAIN.BIN`.

## 1. Text rendering pipeline (**verified**)

- Outer string loop: `0x80028a50(ctx, str)`
  - Initializes:
    - `0x80066b2c = 1` (style/color flag)
    - `0x80066b2d = 1` (kana/half-width bank: `1` = hiragana / normal bank, `0` = katakana / alt bank `+0x60`)
    - `0x80066b2e = 2` (width mode: `0` = suppress, `1` = 8×12 half-width ASCII, `2` = 12×12 full-width)
    - `0xe8($gp) = 0`, `ctx->0x0f = 0`.
  - Context struct (`$ctx`):
    - `+0x04` (u8): choice X indent (set by `0x07`)
    - `+0x05` (u8): choice Y indent (set by `0x08`)
    - `+0x06` (u16): cursor X
    - `+0x08` (u16): cursor Y
    - `+0x0f` (u8): typing accumulator (stepped by `10` in `0x80027440`)
    - `+0x10` (u8): typing delay (set by `0x0c`)
    - `+0x11` (u8): text color index (set by `0x0e`)
- Special single-byte characters handled directly in `0x80028a50` (before mode dispatch):
  - `0x00`: end of string (pops return pointer if `0xe0($gp) != 0` via `0x80028174`)
  - `0x01..0x1f`: control code dispatcher `0x80028498` (jump table at `0x80010ac0`)
  - `0x60` (`` ` ``): half-width space (`0x20` via `0x80027c0c`)
  - `0x7a` (`z`): full-width ellipsis `…` (`0x8163` via `0x80027910`)
  - `0xa0`: `0xffa4` via `0x80027c0c`
- Byte classifier `0x80028768`:
  - `0x00..0x1f`: class 0
  - `0x20..0x2f`, `0x3a..0x40`, `0x5b..0x60`, `0x7b..0x7f`: class 1
  - `0x30..0x39`: class 2
  - `0x41..0x5a`: class 3
  - `0x61..0x7a`: class 4
  - `0x80..0x9f`: class 5 (2-byte Shift-JIS lead)
  - `0xa0..0xdf`: class 6 (1-byte kana)
  - `0xe0..0xff`: class 7 (2-byte Shift-JIS lead)
- Dispatch by width mode (`0x80066b2e`) for bytes `0x20..0x80` and `0xa0..0xdf`:
  - Mode `0`: `0x80028a20` (no-op / consume)
  - Mode `1`: `0x80028980` → `0x80027c0c` (**8×12 half-width ASCII**, 1-byte glyphs)
  - Mode `2`: `0x8002881c` → `0x80027910` (**12×12 full-width**)
    - Class 1–3 (`0x20..0x5f`): lookup in `0x80010b40[b]` (full-width ASCII / punctuation)
    - Class 4 (`0x61..0x79`): `0x80010b40[b]` (`が..ぽ`) if `0x80066b2d != 0`, else `0x80010b80[b]` (`ガ..ポ`)
    - Class 6 (`0xa0..0xdf`): `0x80010b40[b]` (hiragana) if `0x80066b2d != 0`, else `0x80010bc0[b]` (katakana)
    - Class 5/7 (`0x80..0x9f`, `0xe0..0xff`): 2-byte Shift-JIS pair passed to `0x80027910`
- Lead bytes `0x81..0x9f` and `0xe0..0xff` always go directly to `0x8002881c` as 2-byte Shift-JIS regardless of width mode.
- **English note:** the engine **already supports native 8×12 half-width ASCII** via `width_mode = 1` (`0x04`). Lowercase `a..z` glyphs are currently occupied by voiced kana in `DATAMAIN[2]`, so Phase 5 will load lowercase ASCII glyphs into those slots (or patch `0x80028a50` for VWF and bypass the `0x60`/`0x7a`/`0xa0` intercepts).

## 2. Control codes `0x01..0x1f` (**verified**, jump table `0x80010ac0`)

| Byte | Args | Handler | Effect |
|---|---|---|---|
| `0x01` | 0 | `0x800284e4` | `0x80066b2d = 1` (hiragana / normal half-width font bank) |
| `0x02` | 0 | `0x800284f8` | `0x80066b2d = 0` (katakana / alt/highlight half-width font bank `+0x60`) |
| `0x03` | 0 | `0x80028508` | `0x80066b2e = 0` (width mode: suppress) |
| `0x04` | 0 | `0x80028518` | `0x80066b2e = 1` (width mode: 8×12 half-width) |
| `0x05` | 0 | `0x8002852c` | `0x80066b2e = 2` (width mode: 12×12 full-width) |
| `0x06` | 0 | `0x800285f8` | Register choice item at `(x + indent_x*4, y + indent_y*4)` (`0x800267b4`), reset delay |
| `0x07` | 1 | `0x800285c0` | `ctx->0x04 = arg` (choice X indent) |
| `0x08` | 1 | `0x800285dc` | `ctx->0x05 = arg` (choice Y indent) |
| `0x09` | 0 | `0x80028560` | Wait/pause for button press (`0x80027df8`) |
| `0x0a` | 0 | `0x80028550` | Page clear / scroll (`0x8002740c`) |
| `0x0b` | 0 | `0x80028744` | No-op |
| `0x0c` | 1 | `0x800285a4` | `ctx->0x10 = arg` (typing delay) |
| `0x0d` | 0 | `0x80028540` | Newline (`0x800273c4`) |
| `0x0e` | 1 | `0x80028588` | `ctx->0x11 = arg` (text color) |
| `0x0f` | 0 | `0x80028744` | No-op |
| `0x10` | 1 | `0x80028570` | Call `0x80027f2c(arg)` (voice/SE/speed trigger — **guess**: verify in Phase 2/5) |
| `0x11` | 1 | `0x80028638` | Format integer arg popped from `0x424($gp)` via `0x800281b8(arg, val)` |
| `0x12` | 0 | `0x8002869c` | Substitute string pointer popped from `0x424($gp)` |
| `0x13` | 1 | `0x80028654` | Format indexed value from `0x8009ce68[0x694($gp)++]` via `0x800281b8(arg, val)` |
| `0x14` | 0 | `0x800286c8` | Substitute string from `0x800280e0()` |
| `0x15` | 0 | `0x800286e0` | Substitute active prince name (`[0x800670dc] + 0x0c`) |
| `0x16` | 1 | `0x80028700` | Substitute string/name from `0x800282c4(arg)` |
| `0x17..0x1e` | 0 | `0x80028744` | No-op |
| `0x1f` | 1 | `0x80028724` | Fixed macro string from `0x80050330[arg]`: `0`=`王子様`, `1`=`王子`, `2`=`冒険` |

Note: `0x09`–`0x16` handlers for `0x10`, `0x14`, `0x16` exact semantic labels should be confirmed in emulator QA; argument counts are **verified** directly from `0x80028498`.

## 3. Fonts (**verified**)

- **Half-width 8×12 1bpp font:** `DATA/DATAMAIN.BIN[2]` (3,072 B = 256 × 12 B), pointed to by `0x5e8($gp)`.
  - Indexed via `0x800256f4(code, style)`:
    - `0x20..0x7f` → `code - 0x20` (`0x00..0x5f`)
    - `0x80..0x9f` → `0x10`
    - `0xa0..0xdf` → `code - 0x40` (`0x60..0x9f`)
    - `0xff` → `0xef` (remapped from Shift-JIS `0x8394` `ヴ` at `0x80027954`)
    - When `style == 0` (`0x80066b2d == 0`) and mapped index `>= 0x40`, adds `0x60` (alt bank for katakana/voiced katakana).
  - Unpacked to 4bpp by `0x800259f8` (12 rows × 4 bytes = 48 B; `0x34` B buffer allocated in `0x80027944`).
- **Full-width 12×12 1bpp font:** `DATA/DATAMAIN.BIN[0]` (63,276 B), pointed to by `0x5f4($gp)`.
  - First 40 bytes: 20 `u16` row offsets (`0x28`, `0x7d2`, `0x1456`, ...), mapped from Shift-JIS high bytes `0x81..0x83`, `0x88..0x98` via `SLPS_008.58` `0x8001094c`.
  - Each glyph is 18 bytes (`12 rows × 12 bits`).
  - 4 extra inline glyphs in `SLPS_008.58` at `0x800502e0` (`0x81a1`), `0x800502f4` (`0x819f`), `0x80050308` (`0x8161`), `0x8005031c` (`0x9281`).

## 4. Script ranges and pointer format (**verified** for layout; full extractor in Phase 4)

All game script text lives uncompressed in `SLPS_008.58` and `MOD/*.BIN` (heuristic scan of all `DATA/`/`BATTLE/`/`FACE/`/`MAP/`/`MM/`/`ROOM/`/`SOUND/`/`VISUAL/` archives found only sprite/CG data, though Phase 4 must also scan decompressed payloads for safety).

Strings are NUL-terminated and referenced by:
1. 32-bit absolute RAM pointers in `.data` tables (`0x800xxxxx`).
2. MIPS `lui` + `addiu`/`ori` pairs inside `.text`.

| File | Size | Data end (`.text` start) | Approx strings | Approx text bytes | Contents |
|---|---|---|---|---|---|
| `SLPS_008.58` | 358,400 | `0x00be10` (body `0x800..`) | 94 | 1,185 | System/save strings, map names, dungeon banners, debug errors |
| `MOD/GMAIN.BIN` | 221,888 | `0x18e08` | 1,749 | 69,914 | Main game loop & dialogue |
| `MOD/WEND.BIN` | 91,268 | `0x08990` | 678 | 29,413 | Weekend / ending events |
| `MOD/GSUB.BIN` | 118,008 | `0x06c9c` | 422 | 15,244 | Sub-events / camp / items / rest |
| `MOD/GAME.BIN` | 155,948 | `0x04458` | 487 | 7,422 | Board-game UI, items, stats |
| `MOD/MAJOR.BIN` | 34,016 | `0x026f4` | 169 | 6,659 | Marjoram's mansion |
| `MOD/FINAL.BIN` | 45,984 | `0x0292c` | 213 | 6,632 | King election / finale |
| `MOD/NIGYO.BIN` | 23,660 | `0x018f4` | 108 | 4,730 | Mermaid Island |
| `MOD/NEPTI.BIN` | 24,408 | `0x01574` | 94 | 3,906 | Pirate Ship |
| `MOD/YAROH.BIN` | 46,812 | `0x032d8` | 99 | 3,607 | Arena / fighting tournament |
| `MOD/BTL.BIN` | 108,716 | `0x0398c` | 197 | 3,394 | Battle UI & messages |
| `MOD/YOSEI.BIN` | 17,464 | `0x00fe8` | 77 | 3,094 | Fairy Forest |
| `MOD/KOZAN.BIN` | 23,332 | `0x01488` | 66 | 2,557 | Savory Mine |
| `MOD/TITLE.BIN` | 99,800 | `0x02d50` | 94 | 2,402 | Title, mode select, setup |
| `MOD/SEDOH.BIN` | 15,916 | `0x00c04` | 62 | 2,389 | Cursed Cathedral |
| `MOD/WEDD.BIN` | 14,372 | `0x00c10` | 142 | 2,245 | Ending / wedding credits |
| `MOD/STEBI.BIN` | 11,280 | `0x00a40` | 51 | 2,006 | Stevia's Tomb |
| `MOD/GOPEN.BIN` | 3,556 | `0x00830` | 31 | 1,731 | Opening speech (verify if used) |
| `MOD/HOKORA.BIN` | 15,844 | `0x00b5c` | 40 | 1,596 | Scorching Shrine |
| `MOD/TENKU.BIN` | 16,420 | `0x00904` | 38 | 1,595 | Sky Tower |
| `MOD/ANISU.BIN` | 11,328 | `0x007fc` | 37 | 1,577 | Anise Waterworks |
| `MOD/WORLD.BIN` | 9,100 | `0x00c24` | 36 | 1,207 | World map |
| `MOD/TEST2.BIN` | 20,576 | `0x00b44` | 7 | 67 | Debug room (`ぼす部屋`) |
| **Total** | | | **~4,961** | **~174 KB** | |

Note: `SLPS_008.58` also contains `0x80010b40..0x80010dc0` (jump tables & 1-byte kana → SJIS maps), memory-card strings (`BISLPS-00858NEXT000*` / `BISLPS-00858NEXTSYS` — **do not translate ASCII IDs**, only Shift-JIS save display labels), and `printf` debug strings (mark `data` in Phase 4).
