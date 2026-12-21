# English text: engine patch, insertion, boxes

**verified** unless marked: `tests/test_english.py`, the shots in `docs/boxes/`, and side-by-side boots of the original and
the patched engine without English (title, gmain, yaroh, test2, nepti, wend scenes).

## Engine (`asm/vwf.asm`, `tools/en.py`)
- Control code `0x17` (unused in the original) switches the renderer to width mode 3. `en.encode` puts it first in every
  English string; the Japanese modes still draw as before.
- Mode 3: `0x20..0x7e` ASCII, `0x7f` = `…`, `0x80` = `♥`, `0x81..0x83` + byte = kana and symbols from the 12x12 font,
  `0x84..0xff` = dictionary entry (`script/dict.txt`; rebuild with `en.py dict`). No kanji in mode 3.
- Font: Helvetica 12, average 6 px a letter. It is appended to `DATAMAIN.BIN[2]`, which grows the file from 93,308 to about
  96,100 B. All scenes toured so far run with it (**guess**: the loader sizes its buffer from the file). The opening movie still plays identically after
  the files behind it move.
- The engine breaks a line in mid-word at the window's edge. A line may be exactly as wide as its window.

## Insertion (`tools/insert.py`)
- Strings move into the space of the Japanese ones, then past the end of the overlay; pointers and `lui`/low pairs are
  rewritten in every binary that uses them. **SLPS_008.58 cannot grow**: its English must fit its Japanese plus the dictionary.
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

## Hazards for phases 6 and 7
- **Fixed buffers.** The girl profile copies each field into 32 B (`0x800b2b54..`), the prince status screen into 32 B slots
  (`0x800b37b4`), with `王子` and the two level lines copied by constant length (5, 21, 21 B). Byte limits are in `boxes_manual.tsv`.
- **Name entry** (`TITLE_001018`, `TITLE_001030`, `TITLE_001100..001560`): a kana grid, plus lists of random names glued to
  suffixes. It needs a Latin grid and new lists, not a translation. `fit.INSERTS` assumes names up to 60 px.
- **Memory-card titles** (`SLPS_001940`, `SLPS_0019A8`) go through `sprintf` into the card's directory: Shift-JIS full-width
  letters, not `en.encode`.
- **Name tags** are 80 px wide: "Coriander's foster father" needs a wider window (`0x8002ffc4`, `0x80030098`).
- Windows sized by constants (`WIN` calls, `0x800c3ce8(columns, rows)`) can be widened by patching the constant.
- Profile name window: x = 194, so only 126 of its 150 px are on screen.
