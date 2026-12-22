# English text: engine patch, insertion, boxes

**verified** unless marked: `tests/test_english.py`, the shots in `docs/boxes/`, and side-by-side boots of the original and
the patched engine without English (title, gmain, yaroh, test2, nepti, wend scenes).

## Engine (`asm/vwf.asm`, `tools/en.py`)
- Control code `0x17` (unused in the original) switches the renderer to width mode 3. `en.encode` puts it first in every
  English string; the Japanese modes still draw as before.
- Mode 3: `0x20..0x7e` ASCII, `0x7f` = `…`, `0x80` = `♥`, `0x81..0x83` + byte = kana and symbols from the 12x12 font,
  `0x84..0xff` = dictionary entry (`script/dict.txt`, 200 words; rebuild with `en.py dict`, 35 s). No kanji in mode 3.
- `0x81..0x83` + `0x01..0x3f` (never a Shift-JIS pair) = 189 more entries: the rest of the dictionary, then **spilled
  strings**. A binary whose English doesn't fit gives up its longest strings (`en.spill`): they lie whole in the font file
  and a two-byte code stays behind. About 30, all in GSUB; `can_spill` fails the build when the slots run out.
- An entry is pushed like the game's own inserted strings (stack of 4). Over a wait the patch saves 3 levels: spilled
  string, item name, dictionary word. Verified in the test room (`work/spillshot.py`).
- Font: Helvetica 12, average 6 px a letter. It is appended to `DATAMAIN.BIN[2]`, which grows the file from 93,308 to about
  100,400 B. All scenes toured so far run with it (**guess**: the loader sizes its buffer from the file). The opening movie still plays identically after
  the files behind it move.
- The engine breaks a line in mid-word at the window's edge. A line may be exactly as wide as its window.

## Insertion (`tools/insert.py`)
- Strings move into the space of the Japanese ones, then past the end of the overlay; pointers and `lui`/low pairs are
  rewritten in every binary that uses them. **SLPS_008.58 cannot grow**: its English must fit its Japanese; what doesn't
  is spilled (above). Window sizes and positions changed in code: `tools/wider.py`.
- `script/nontext.txt` lists what decodes as text but isn't: number tables, animation scripts, `0x80020fd0` debug log
  lines (off in retail), a table nobody reads, and `GOPEN.BIN`, whose name no
  binary references (`disc.md`). If any of it shows up Japanese in QA, take it off the list and run `extract.py --update`.

## Boxes (`tools/fit.py`, `tools/debug/windows.py`, `script/boxes_manual.tsv`, `docs/boxes.tsv`)
- Text is limited by its window's pixel size alone, so a box group is a window size, or a table column. A column is as wide
  as its widest Japanese entry: the original draws that much in the same place.
- Speech (`SAY`, `SPEAK`) goes into the window opened last (`0x800670b8`), else the dialogue window: 240x48, 3 rows.
- `fit.layout` breaks speech at spaces and centres name tags. Translators write no `{nl}` in speech; a new page is `{wait}{page}`.
- `docs/boxes/WxH.png`: a window of that size in the test room, rows filled to the exact limit (`tools/debug/boxshots.py`).
  They prove the size, not the surroundings: neighbours on the real screens are phase 8's job.

## Speakers (`tools/debug/speakers.py`, `script/speakers.tsv`)
- `SPEAK` (`0x800be54c`) takes the speaker's number, the voice clip and the text, so the code proves who says 2,859 lines:
  0 Chamomile, 1 Caraway, 2 Coriander, 3 Anise, 4 Dill, 5 Fennel, 6 Myeline, 7 Saffron, 8 Cumin, 9 Rosemary, 10 Ginger,
  11 Chicory, 12 Angelica, 0x12 King Henry, 0x17 Mignonette. The tests fail when `speakers.tsv` names someone else.
- A line several people share (`FINAL_001520` "I'm sorry!", 14 voices) must stay neutral: no "dearie", no "like,".
- 21 calls build the text or the speaker at run time and are not checked, nor are lines drawn without `SPEAK`.

## Left without English on purpose
- `YAROH_000E40`, the scoreboard's number row: spaces and `{str}` only. Its numbers are padded with byte `0x20`, 12 px in
  the Japanese mode but 4 px in mode 3, where the columns would drift. The header `YAROH_000E1C` is spaced to sit over
  the columns instead (each word's middle within 2 px of its numbers; seen in the test room with the real bytes).
- `BTL_0015F4`, `GAME_000648`, `GAME_000A10`, `GAME_000A54`, `GAME_000E94`, `TITLE_0000CC`: Latin letters, digits, blanks.

## Hazards for phases 6 and 7
- **Fixed buffers.** The girl profile copies each field into 32 B (`0x800b2b54..`), the prince status screen into 32 B slots
  (`0x800b37b4`), with `王子` and the two level lines copied by constant length (5, 21, 21 B). Byte limits are in `boxes_manual.tsv`.
- **Name entry (`asm/title.asm`, `asm/vwf.asm` `sub_enter`, `en.RAW_ASCII_IDS`, `en.ASM_OWNED_IDS`) — verified:**
  - `TITLE.BIN` stores plain 1-byte ASCII capped to **both** `MAX_CHARS = 10` typed chars (`MAX_NAME = 12` with random
    suffix) and `MAX_PX = 60` Helvetica 12 pixels (matching `tools/fit.py`'s `INSERTS["prince"]`/`c14`/`C16_PRINCE` and
    the 64 px spacing of confirm-screen prince labels) in the preview buffer `[0x800bb458] + 0x2c`, `prince + 0x0e`
    (16 B), and main game struct `0x80096a28` (14 B = 13 + NUL, followed by a live byte at `0x80096a36`).
  - `0x800a4030` (`TITLE_001030`) holds the 83 ASCII chars matching `TITLE_0007F0`, and `0x800a4084` holds the 83
    matching Shift-JIS `u16` glyphs for the hopping sprite (`0x8166`/`0x8168` for quotes). `0x800a38b4` and `0x800a38bc`
    start with `0x17` so both the preview and the confirm-screen labels draw in VWF mode 3.
  - `$s2 + 0x2c` (`PENDING_BUF`, already zeroed by `0x800a7f1c`) holds the pending ASCII shadow buffer so rapid typing
    before the hopping sprite lands still measures exact pixel width. `try_add_char` / `try_add_char_2` (at `0x800a837c`,
    bodies in the dead u32/`prince+0x20` slots at `0x800a8400` and `0x800a82a0`) reject any character that would push
    the name past `MAX_CHARS` or `MAX_PX = 60`; `0x800a844c` auto-jumps the cursor to `^` (`0x54`) when `pos == MAX_CHARS`
    or `cur_px > MAX_PX - MIN_ADV` (`>= 58`, since the narrowest grid glyphs are 3 px).
  - `cursor_x` (in the dead hiragana loop at `0x800aad8c`) computes exact Helvetica 12 pixel advances for the `_`
    cursor, hopping sprite target x, confirm-screen centring (`0x800aafd4`), and `suffix_trim_px` (at dead `0x800a6e70`,
    loop split into the tails of `0x800a7f34` and `0x800a84b4`), which trims duplicate-name base strings so
    `base[:s0] + suffix` stays `<= MAX_NAME` bytes and `<= MAX_PX = 60` pixels. Confirm-screen label windows keep their
    original `72 px` width (`0x48`), so adjacent 60 px labels on 64 px centres always have at least a 4 px gap.
  - `sub_enter` in `asm/vwf.asm` keeps mode 3 when a mode-3 caller enters `{str}`/`{c14}`/`{prince}`/`{c16}` whose
    first byte is `0x17` or printable ASCII (`0x20..0x7f`). Mode-2 callers (e.g. `YAROH_000E40`) and `>= 0x80` strings
    (old JP saves) stay in mode 2.
  - Minor note for phase 8: `TITLE_0007F0`'s pink `{choice}` cursor shifts slightly relative to proportional letters;
    also verify backspace (`<`), random names/suffixes, Versus Mode colours/durations, and save/reload in-game.
- **Memory-card titles** (`SLPS_001940`, `SLPS_0019A8`): full-width Shift-JIS, `en.card_title`.
- Windows sized by constants (`WIN` calls, `0x800c3ce8(columns, rows)`) can be widened by patching the constant.
- Profile name window: x = 194, so only 126 of its 150 px are on screen.
