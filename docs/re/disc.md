# Disc layout, archives, compression, and memory map

Prior work check: web search confirmed no public English fan translation patch or published format docs exist for
*Next King: Koi no Sennen Oukoku* (`SLPS-00858` / `SLPS-00859`, Alfa System / Bandai, 1997).

## 1. Disc contents (`work/tree/`)

- 3 tracks (`rom.sha1`), unpacked cleanly by `dumpsxiso` (v2.30) and repacked byte-identical by `mkpsxiso` (v2.30).
- `SYSTEM.CNF`: `BOOT = cdrom:\SLPS_008.58;1`, `TCB = 4`, `EVENT = 16`, `STACK = 801FFF00`.
- `SLPS_008.58`: 358,400 bytes (`0x57800` = `0x800` PS-X EXE header + `0x57000` body loaded at `0x80010000`).
  - `pc0 = 0x8001b278`, `gp0 = 0x80066a70`, `t_addr = 0x80010000`, `t_size = 0x57000`, `s_addr = 0x801ffff0`.
  - Code begins around file offset `0xbe10` (RAM `0x8001b610`); `.data`/`.rodata` precedes it (`0x800..0xbe10`, plus trailing tables at `0x40ac8..` and `0x502e0..`).
- Directories (372 plain files total):
  - `MOD/` (24 files, 1.08 MB): code + data overlays (uncompressed).
  - `DATA/` (66 files, 5.48 MB): archives (fonts, UI, portraits, sprites, calendars, CGs).
  - `BATTLE/` (66 files, 1.63 MB): battle UI font (`DATAIT.BIN`), effects, monsters, stages, fighters.
  - `FACE/` (46 files, 1.35 MB): portrait archives.
  - `MAP/` (18 files, 2.31 MB): map archives.
  - `MM/` (25 files, 0.31 MB): mini-map / monster archives.
  - `ROOM/` (12 files, 0.26 MB): room background archives.
  - `SOUND/` (56 files, 6.89 MB): `SE.BIN` + BGM archives (`pBAV` VAB + `pQES` SEQ).
  - `VISUAL/` (30 files, 5.52 MB): event/swimsuit CG archives.
  - `STR/` (22 files, 138.79 MB): raw 2336-byte-sector PSX STR movies (`mod 2336 == 0`).
  - `XA/` (2 files, 346.61 MB): `NEXT.XA` (279 MB), `NEXT37.XA` (84 MB) voiced dialogue streams.
  - `DA/` (2 files, 66.02 MB): `E_SNG.WAV`, `E_SNG_J.WAV` (CD-DA ending songs, 34,612,076 B each).

## 2. `.BIN` archive container (**verified**)

All 318 `.BIN` files in `BATTLE/`, `DATA/`, `FACE/`, `MAP/`, `MM/`, `ROOM/`, `SOUND/`, `VISUAL/` (except 4-byte empty `DATA/DTSUB.BIN`) use one flat archive format:

- Offset `0x00`: `u32 header`
  - Low 16 bits (`header & 0xffff`): `count` (number of chunks).
  - High 16 bits (`header >> 16`): resource ID base (verified in `SLPS_008.58` at `0x80029a9c`: `SOUND\SE.BIN` has `hi = 0x0f00` and is loaded with IDs `0x0f00`, `0x0f01`).
- Offset `0x04`: `u32 offsets[count]`. Chunk `i` runs from `offsets[i]` to `offsets[i+1]` (last chunk runs to EOF). `offsets[0] == (count + 1) * 4`.

## 3. Image header and LZSS compression (**verified**)

Verified from disassembly of `SLPS_008.58` (`0x80025ea0` decompressor, `0x80026110..0x8002628c` chunk loop & header parser) and by decompressing 100% of `DATA/DATATTL.BIN`, `DATA/DATAMAIN.BIN`, `DATA/DATAIT.BIN`, and `DATA/DATAPRIN.BIN` to exact expected byte counts (`pad <= 3`).

- **CLUT chunk:** `u16 count`, `u32 flags/zero`, `u16 bgr555[count]`. (256-color CLUT = 516 bytes starting `00 01 00 00 00 00`; 16-color CLUT = 36 bytes starting `10 00 00 00 00 00`.)
- **Image chunk header (8 bytes):**
  - `u16 w` (width in 16-bit VRAM halfwords; for 8bpp images, pixel width = `w * 2`).
  - `u16 h_flags`: height = `h_flags & 0x3fff`; top 2 bits (`>> 14`) are format/compression flags (`0x4000` = LZSS-compressed).
  - `u16 vram_x`, `u16 vram_y`.
- **Total uncompressed size:** `total = w * h * 2` bytes.
- **Chunking rule (`0x80026144`):** streams larger than `0xffff` bytes are split into sequential LZSS blocks of max size `0x10000 - (0x10000 % (w * 2))` bytes (largest multiple of row width fitting in 64 KB). The decompressor saves its source pointer in `0x418($gp)` and resumes on the next block when called with `a0 = -1`.
- **LZSS stream (`0x80025ea0`):** LSB-first 8-bit flag bytes.
  - Bit `1`: literal byte (`*dst++ = *src++`).
  - Bit `0`, next bit `1` (short match): `v = *src++`. `len = (v >> 6) + 2` (2..5), `disp = v | ~0x3f` (-64..-1).
  - Bit `0`, next bit `0` (long match): `v = (src[0] << 8) | src[1]; src += 2`. `n = v >> 12`, `disp = v | ~0xfff` (-4096..-1).
    - `n != 0`: `len = n + 2` (3..17).
    - `n == 0`: `b2 = *src++`. If `b2 == 0`, end of block. Else `len = b2 + 2` (3..257).
  - Total compressed images across the disc: 7,061 chunks.

## 4. RAM and overlay memory map (**verified**)

Verified from `SLPS_008.58` startup (`0x8001b278..0x8001b308`), heap init (`0x8001b5d0`), and overlay loaders (`0x8001c190`, `0x8001e778`, `0x8001e79c`), plus pointer alignment scans of every `MOD/*.BIN`.

| RAM range | Contents | Notes |
|---|---|---|
| `0x80010000..0x80066fff` | `SLPS_008.58` | Resident EXE (`$gp = 0x80066a70`) |
| `0x80066dec..0x800a2f87` | BSS | Zeroed at boot (`0x8001b278`) |
| `0x800a3000..` | **Slot 1 overlay** | Base from `[0x80011e30] = 0x800a3000` (`0x8001c190`). `TITLE.BIN` (`0x185d8`), `GAME.BIN` (`0x2612c`, ends `0x800c912c`). |
| `0x800ca000..` | **Slot 2 overlay** | Hardcoded in `0x8001e778`. Loaded by `GAME.BIN` (`GMAIN`, `GSUB`, `FINAL`, `TEST2`, `WEDD`, `WEND`, `WORLD`, `YAROH`) and `TITLE.BIN` (`WEDD`). Largest: `GMAIN.BIN` (`0x362c0`, ends `0x801002c0`). |
| `0x800e7000..` | **Slot 3 overlay** | Hardcoded in `0x8001e79c`. Loaded by `GSUB.BIN` (`ANISU`, `HOKORA`, `KOZAN`, `MAJOR`, `NEPTI`, `NIGYO`, `SEDOH`, `STEBI`, `TENKU`, `YOSEI`) and `GAME.BIN` (`BTL.BIN`, `0x1a8ac`, ends `0x801018ac`). |
| `align2048(overlay_end)..0x801f7fff` | Heap | `0x8001e7b4` passes `align4(end)` to `0x8001e268` (rounds up to `0x800`), reserving `0x8000` (32 KB, `[0x80053f34]`) below stack `0x801ffff0`. |

Unused/stale overlays (**guess**, based on broken call targets or zero size):
- `MOD/GBTL.BIN` (92 bytes): references `0x800f8000` and calls mid-function into `SLPS_008.58` (`0x80025f20` LZSS, `0x80021bb8`).
- `MOD/GOPEN.BIN` (3,556 bytes): base `0x800b6000`, no `MOD\` references found in EXE or other overlays (verify at runtime in Phase 2/8).
- `MOD/MENU.BIN` (0 bytes).

## 5. Free space and expansion strategy (**verified**)

- In `SLPS_008.58`, zero-filled gaps exist at file `0x426f8..0x428fa` (`0x202` B), `0x43634..0x4469c` (`0x1068` B), `0x449c4..0x44ddc` (`0x418` B), and `0x575ea..0x57800` (`0x216` B) — **candidates only** until trap-tested in Phase 5.
- Every `MOD/*.BIN` stores its `.data`/strings first and `.text`/code immediately after. Because Slot 2 (`0x800ca000`) and Slot 3 (`0x800e7000`) have nearly 1 MB of heap space above `0x80102000`, expanded English strings can be **appended to the end of each `MOD/*.BIN`** (leaving every `.text` instruction and branch offset untouched) and only string pointers / `lui`+`addiu` pairs need repointing. Confirm that Slot 1 (`GAME.BIN`, ends `0x800c912c`) does not collide with Slot 2 (`0x800ca000`, leaving only `0xed4` = 3,796 B headroom before `0x800ca000`!) — if `GAME.BIN` grows past `0xed4` B, relocate its string pool above `0x80102000` or shift Slot 2/3 bases slightly.

## 6. Top-level and overlay dispatchers (**verified**)

Verified from disassembly and live `scene_states.py regen` (26/26 ok in `work/states/`):
- **EXE loop (`SLPS_008.58` `0x8001c15c`):** reads `u8 [0x80067054]` and indexes table `0x800502c8` (`[0]`=`TITLE.BIN` `0x800a62cc`, `[1]`=`GAME.BIN` `0x800ab7dc` main, `[2]`=`GAME.BIN` `0x800abc20` -> `TEST2.BIN`).
- **Movie skip:** `u32 [0x80067050] != 0` skips Bandai & `OP.STR` in `TITLE.BIN` (`0x800a9c88`), landing on the title menu by frame 1500.
- **`GAME.BIN` dispatcher (`0x800bcab8`, table `0x800c5f30`, 15 entries):**
  - `[0]` `GMAIN.BIN` (`0x800e348c`), `[1]` `GSUB.BIN` (`0x800d2434`), `[2]` `BTL.BIN` (`0x800eab14`, **developer battle test menu**; loads into Slot 3 only when arg `a0 == 2` at `0x800bcafc`), `[3]` `WEND.BIN` (`0x800d2a70`, empty `jr $ra; nop` stub), `[4]` `WEND.BIN` (`0x800d2990`, MVP announcement), `[5]` `FINAL.BIN` (`0x800cc92c`, King election), `[6]` `FINAL.BIN` (`0x800d4a0c`, voter check), `[7]` `WEDD.BIN` (`0x800caf54`, wedding ending for `u32 [0x8006717c]` `0..12`), `[8]` `FINAL.BIN` (`0x800ccd54`, empty stub), `[9]` `YAROH.BIN` (`0x800d2508`, tournament), `[10]` `WEND.BIN` (`0x800de070`, opening speech), `[11]` `WORLD.BIN` (`0x800cb140`, world map), `[12]` `WEND.BIN` (`0x800ddc70`, royal announcement for `month=6, day=14`), `[13]` `TEST2.BIN` (`0x800cabdc`, **developer boss/map test room**), `[14]` `WEND.BIN` (`0x800de220`).
- **Save checksums (`SLPS_008.58`):** unsigned 32-bit byte sums — `0x8002caac` (`0xc7c` bytes stored at `+0xc7c` for `BISLPS-00858NEXT000*` payload `0x800969fc..0x8009767b`), `0x8002cad8` (`0x18` bytes stored at `+0x18` for `BISLPS-00858NEXTSYS`). Full map in `tools/debug/save_layout.md`.
- **Debug tools (`tools/debug/`):** `warp.lua` (pure data-table redirection, no `--debugger`), `scenes.tsv` (26 proven scenes), `strview.lua` (hooks `0x80028a50` with `--debugger`), `save.py` (PS1 `.mcd` editor + checksum fixer).
