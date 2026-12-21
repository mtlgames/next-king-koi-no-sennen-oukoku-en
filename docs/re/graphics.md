# Graphics-text and FMV/audio survey

Per D5 (`docs/decisions.md`), all graphics text is in scope (translate titles, menus, banners, cards; keep the original Japanese logo only if no official English version exists). All archive images below were decompressed with the verified LZSS decoder from `SLPS_008.58` (`0x80025ea0`) and visually inspected.

**State, 2026-12-22:** every row below is redrawn (`gfx/out/`, drawn by `tools/gfx_labels.py`, imported by `tools/gfx.py`
in the build), also `DATATTL.BIN[16]` (マスターまであと) and `BATTLE/DATAIT.BIN[1]` (weekday kanji), which the first survey
missed. Kept Japanese: the logo (rows 2, 3, 9 and its flash in the opening; D5, it has no official English version) and
the 体 / 心 scrolls in Myeline's dojo (`MAR_B1_D[33]`, scenery). `work/sweep.py` put every image chunk on 27 contact
sheets and the review agent read them all: no other Japanese. Section 2 is done with that.
Opening movie: `tools/movie.py` (section 3).

## 1. Archive graphics containing Japanese text (**verified**)

| # | Source | Size | Screen / element | Japanese text | State / plan |
|---|---|---|---|---|---|
| 1 | `DATA/DATATTL.BIN[6]` | 90×128 | Title menu buttons (normal + selected states) | シナリオモード, たいせんモード, ゲームのつづき, ゲームのまえに | in scope — redraw (may need wider slot/box check in `MOD/TITLE.BIN`) |
| 2 | `DATA/DATATTL.BIN[14]` | 244×96 | Title logo | `NEXT KING` / ネクストキング / 恋の千年王国 | in scope — D5: keep JP logo or add English subtitle (note: `NEXT KING` already English) |
| 3 | `DATA/DATAMAIN.BIN[5]` (+ `[7]`) | 256×256 | Filmstrip loading/transition card | `NEXT KING` / ネクストキング / 恋の千年王国 | in scope — match logo decision with #2 |
| 4 | `DATA/DATAMAIN.BIN[9]` + `[11]` | 252×134 + 58×134 | Loading banner | ちょっとまっててネ♥ | in scope — redraw (e.g. "Just a moment! ♥") |
| 5 | `DATA/DATA.BIN[0]` | 120×168 | Calendar HUD header strip | 月火水木金土日 (note: `January`..`December` already English below it) | in scope — redraw as `Mo Tu We Th Fr Sa Su` or single-letter days |
| 6 | `DATA/DATAIT.BIN[1]` | 256×256 | UI bitmap font sheet | 年月火水木金土日 | in scope — check where drawn in-game (Phase 2/5) |
| 7 | `DATA/DATACAL.BIN[0]` | 254×224 | Calendar HUD & dice button | 月, 日, 残り日数, 日, 月火水木金土日 | in scope — redraw |
| 8 | `DATA/DATACAL.BIN[4,8,12,16,20,24,28,32,36,40,44,48]` | 256×160 ×12 | 12 monthly calendar grids | 月 火 水 木 金 土 日 (column headers) | in scope — redraw headers on all 12 sheets |
| 9 | `DATA/DATAPRIN.BIN[14]` | 204×208 | Status/Item screen frame | `-ITEM-` / `NEXT KING` / ネクストキング / 恋の千年王国 | in scope — match logo decision with #2 |
| 10 | `DATA/DATAPRIN.BIN[20]` + `[22]` | 256×227 + 56×226 | Prince status screen — 12 stat labels | 知識, 気品, 勇気, 正義, 指導力, 運勢, 芸術性, 道徳心, 忍耐力, 社交性, 商才, 探求心 | in scope — redraw all 12 stat labels |
| 11 | `DATA/YAROTTL.BIN[0]` | 234×215 | Tournament season card (Autumn) | 秋 | in scope — redraw (`Autumn`) |
| 12 | `DATA/YAROTTL.BIN[1]` | 244×239 | Tournament season card (Winter) | 冬 | in scope — redraw (`Winter`) |
| 13 | `DATA/YAROTTL.BIN[2]` | 240×224 | Tournament season card (Spring) | 春 | in scope — redraw (`Spring`) |
| 14 | `DATA/YAROTTL.BIN[3]` | 234×218 | Tournament season card (Summer) | 夏 | in scope — redraw (`Summer`) |
| 15 | `DATA/YAROTTL.BIN[5]` | 318×156 | Tournament title banner | 格闘大会 | in scope — redraw (`Tournament`) |

Already English (no redraw needed):
- `DATA/DATATTL.BIN[8]` (`© PLEX © BANDAI·MARS 1997`)
- `DATA/DATATTL.BIN[2]`/`[18]` (`HERB LAND` crest)
- `DATA/DATAGR.BIN[0]` (`Birthday:`, `Age:`, `Blood`, `Height:`, `cm`, `B:`, `W:`, `H:`, `Collection`)
- `DATA/DATAPRIN.BIN[16]` (`[Status]`)
- `DATA/DATACAL.BIN[2]` (digits 1..31 only), `DATA/DATAPRIN.BIN[24]` (0..99 digits only)

## 2. Swept in phase 6 (`work/sweep.py`, all image chunks): no other Japanese

What the sweep covered, and what phase 8 still confirms on screen:

- Mid-game/dungeon/ending/game-over screens reached via Phase 2 debug warps (e.g. `DATA/FLOG.BIN`, `DATA/TOWN.BIN`, `DATA/KINGSET.BIN`, `DATA/YAROBTL.BIN`, `DATA/DATASTEV.BIN`, `VISUAL/*.BIN`, `MAP/*.BIN`, `ROOM/*.BIN`).
- `DATA/DATATTL.BIN` & `DATA/DATAMAIN.BIN` 4bpp chunks (none flagged so far; confirm with runtime VRAM/PPU dumps in Phase 2).
- Verify whether `DATA/DATATST2.BIN` is used outside `MOD/TEST2.BIN`.

## 3. Movies (`STR/`), voice (`XA/`), and CD-DA (`DA/`) (**verified** file sizes & sector format)

All `STR/*.STR` files are exact 2336-byte sectors (`mod 2336 == 0`). Use `str2352.py` for ffmpeg inspection and `jPSXdec` for frame replacement (watch `patchaudit.py` carry limits per `docs/decisions.md` before re-encoding video!).

- **`STR/OP.STR`** (49.5 MB, ~141 s): Opening FMV. Confirmed Japanese text in video frames (`work/qa/boot/sheet.png`, `sheet_2.png`):
  - Pink prologue scroll text (frame ~2160)
  - Character profile cards (Japanese name/tagline alongside English `AGE`/`BIRTH`/`HEIGHT`/`BLOOD TYPE`)
  - Character name-wall & final title logo overlay (frame ~2880)
  - Official English spellings from the opening movie cards: **Fennel, Anise, Chicory, Myeline, Rosemary, Cumin, Ginger, Coriander, Dill**; name wall adds **Chamomile, Caraway, Saffron**.
  - **Done:** `tools/movie.py` redraws the prologue (frames 23..230), the voice credits on the 12 name cards and the
    taglines on the profile cards with jPSXdec partial replacement. 1,093 frames, about 8.8 MB in the xdelta (limit 16).
    320x208 at 15 fps, 2,118 frames. Output cached in `work/movie/OP.STR`; needs Java and `tools/jpsxdec/`.
- **`STR/BANDAI.STR`** (2.1 MB, ~6 s): Bandai logo.
- **`STR/_BLACK1..10.STR`** (0.8 MB each, ~2.3 s): blank/transition placeholders.
- **10 ending movies** (check for voice/subtitles and on-screen Japanese cards in Phase 2/6):
  - `CAR_00.STR` (~26 s), `CAR_10.STR` (~25 s), `COR_00.STR` (~15 s), `CUM_00.STR` (~9 s), `DIL_00.STR` (~51 s), `GIN_00.STR` (~35 s), `GIN_10.STR` (~37 s), `ROS_00.STR` (~12 s), `ROS_10.STR` (~14 s), `SUF_00.STR` (~21 s).
- **`XA/NEXT.XA`** (279.6 MB), **`XA/NEXT37.XA`** (83.9 MB): voiced dialogue XA streams (text should stay in dialogue boxes).
- **`DA/E_SNG.WAV`** (34.6 MB), **`DA/E_SNG_J.WAV`** (34.6 MB): CD-DA ending vocal tracks (English & Japanese versions — already both on disc!).
