# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [disc.md](disc.md) | Disc layout, `.BIN` archive format, LZSS compression, PSX EXE & overlay memory map, free space | verified (decompression tested on core archives; overlay bases from `SLPS_008.58` disassembly & pointer scans) |
| [text.md](text.md) | Text engine, mixed Shift-JIS / 1-byte kana encoding, control codes `0x01..0x1F`, fonts (`DATAMAIN[0]`/`[2]`), script ranges | verified (`SLPS_008.58` disassembly & decoded `MOD/*.BIN` samples) |
| [english.md](english.md) | The English engine patch, font, insertion, text boxes and their limits, hazards for insertion | verified (`tests/test_english.py`, `docs/boxes/`) |
| [graphics.md](graphics.md) | Graphics-text survey (LZSS UI images, title/menu, calendars, stats, banners) and `STR`/`XA`/`DA` inventory | verified for surveyed archives; mid-game/ending screens still to double-check during Phase 2/8 warps |
