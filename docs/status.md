# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate, not started. Engine, marker build and width gate (phase 5) done 2026-12-22.
- **Done:**
  - Phase 0 (2026-12-22): repo wired (hooks, `rom.sha1` for all 3 tracks, `tools/sk.py`), tools fetched, guard blocks
    canary, emulator selfcheck and smoke pass.
  - Phase 1 (2026-12-22): complete RE notes in `docs/re/` (`disc.md`, `text.md`, `graphics.md`).
  - Phase 2 (2026-12-22): full debug tool under `tools/debug/`:
    - `warp.lua`: pure RAM data-table redirection (no `--debugger`, no code patch for Slot 2; single `ori $a0` patch
      for Slot 3 `BTL.BIN`), plus fast boot-movie skip (`0x80067050 = 1`).
    - `scenes.tsv`: 26 scenes (title, title_all, gmain, battle, wend_intro, wend_04, wend_12, wend_14, final_05,
      final_06, wedd_0/1/6, yaroh, world, test2, and all 10 `GSUB.BIN` dungeon prep screens). `scene_states.py regen`
      passes **26/26 ok** in 27s (`work/states/`), every flag checking a real loaded `.text` byte.
    - `strview.lua`: hooks `0x80028a50(ctx, str)` with `--debugger` to swap in arbitrary RAM string addresses, log
      `TEXT <hex addr>`, and queue screenshots (verified on `test2`).
    - `save.py` + `save_layout.md`: PS1 `.mcd` editor with byte-sum checksums (`0x8002caac` / `0x8002cad8`) and
      directory frame XOR updates.
  - Phase 3 (2026-12-22): `tools/build.py` exposes `repack(out_bin, out_cue, layout=LAYOUT)`; `tests/test_identity.py`
    repacks into a temp directory and verifies all 3 track slices byte-for-byte against `rom.sha1` (`613,573,296` B) plus
    exact `.cue` MSF track offsets (runs inside `tools/check.py` in ~2.2s).
  - Phase 4 (2026-12-22): full script extraction and byte-exact roundtrip verification:
    - Copied `tools/tbl.py` from skill; added `tools/make_tbl.py` generating `tbl/jp.tbl` (32 ctrl, 155 1B, 6,953
      SJIS), `tbl/jp_kata.tbl` (88 entries), and `tbl/jp_half.tbl` (127 entries) straight from `SLPS_008.58`.
    - Added `tools/codec.py` implementing the exact stateful `0x80028a50` decoder/encoder (`bank`, `width_mode`,
      special intercepts `0x60`/`0x7a`/`0xa0`, non-canonical 2-byte SJIS escaping).
    - Added `tools/extract.py` extracting **7,870** entries (**6,868** `todo`, **1,002** `data`, **60** inline, **26**
      `unreferenced_text`) across `SLPS_008.58` (including `.sdata` `0x57330..0x575ea`) and all 22 non-empty
      `MOD/*.BIN` overlays (including trailing pointer tables and `BTL.BIN`'s 60 inline fighter/monster names).
    - Added `tests/test_extract.py` verifying byte-exact `encode(decode())`, every `word`/`lui` ref, and zero
      unexplained gaps in all `.data`/`.sdata` ranges (`tools/check.py`: 6/6 OK in 2.9s).
    - Swept all 319 `.BIN` archives (8,339 chunks): zero hidden text chunks outside `SLPS_008.58` and `MOD/*.BIN`.
  - Phase 5 (2026-12-22), all in `docs/re/english.md`:
    - `asm/vwf.asm` + `tools/en.py`: proportional font, dictionary codes. `tools/insert.py` relocates every string.
      `tools/build.py --marker` builds `build/marker.cue` (every line replaced by `<offset>` filler; boots).
    - `tools/fit.py` (the gate) knows the box of all 6,197 remaining strings: 130 groups, 105 window sizes, each shot
      in-game at its exact limit (`docs/boxes/`). It also wraps speech and centres name tags at build time.
    - 671 more entries ruled non-text (`script/nontext.txt`).
- **Known so far:**
  - Keep `work/tree/` and `work/layout.xml` as the clean unmodified unpack so `tests/test_identity.py` stays green in
    later phases; stage patched files in a separate directory (e.g. `work/build_tree/`).
  - `GAME.BIN` table[3] (`WEND 0x800d2a70`) and table[8] (`FINAL 0x800ccd54`) are empty `jr $ra; nop` stubs.
  - Both `BTL.BIN` (`0x800eab14`, battle test menu) and `TEST2.BIN` (`0x800cabdc`, boss/map test room) are built-in
    developer debug menus left in the retail game.
  - Native 8x12 half-width ASCII rendering (`width_mode = 1`, ctrl `0x04`) already exists in the engine; lowercase
    `a..z` slots in `DATAMAIN[2]` currently hold voiced kana (`が..ぽ` / `ガ..ポ`).
  - `MOD/GAME.BIN` (Slot 1) ends at `0x800c912c`, leaving `0xed4` B before Slot 2 (`0x800ca000`); Slot 2/3 overlays
    have ~1 MB of heap headroom above `0x80102000`.
  - Official spellings from opening movie cards: Fennel, Anise, Chicory, Myeline, Rosemary, Cumin, Ginger, Coriander,
    Dill; name wall adds Chamomile, Caraway, Saffron.
  - Visually verified `gmain`, `battle`, `world`, `wend_intro`, `wend_04`, `wend_12`, `wend_14`, `final_05`, `final_06`,
    `wedd_0`, `yaroh`, `test2`, `d_yosei/tenku/major` proof shots — no new untranslated image-text discovered beyond
    those already in `docs/re/graphics.md` (`秋 / 格闘大会` and `月` HUD confirmed live).
  - `BTL.BIN` has 60 inline fixed-width names in its tail (`0x1585e`/`0x158ea` test names, `0x17a88..0x18bc0` 58
    fighter/monster names with `max=18` bytes). `SLPS_008.58` `.sdata` (`0x57330..0x575ea`) holds the `0x1f` macro
    strings, `%s王子`, 1-byte katakana hero names, `海賊船`, `城下町`, and calendar digits.
  - 6 `.text` starts were refined (`HOKORA 0x0b38`, `KOZAN 0x145c`, `MAJOR 0x2678`, `SEDOH 0x0bfc`, `STEBI 0x0928`,
    `WEDD 0x0be4`).
  - 26 `unreferenced_text` strings (no `word`/`lui` ref in their file) remain in `script/*.json` for verification
    before relocating in Phase 7.
  - `script/game.json` (`0x002558`) has a stray unreferenced `0x39` padding byte at `0x002557` immediately before it.
- **Next:** phase 6. Fill the glossary (names, places, items; style and voices), copy `assets/batches.py` to `tools/` and
  fit its adapter to `script/*.json` and `fit.problems`, write the translator brief (rules of `docs/re/english.md`: no
  `{nl}` in speech, pages of 3 rows), then batches and reviews. Beside it: the graphics text in `docs/re/graphics.md`, the
  Latin name entry, wider name tags, full-width memory-card titles (`docs/re/english.md`, Hazards).
- **Open bugs:** none.
- **Waiting on the user:**
  - Windows Defender blocks the qa-2 PCSX-Redux fork (`Trojan:Script/Wacatac.C!ml`) here and in the sibling repos that
    use it. If you confirm it is a false positive, clear it and refetch with `tools/sk.py fetch_emu.py pcsx --force`
    for faster runs; until then this repo uses the upstream nightly (D7).
  - Keyboard input in the emulator's window is not verified (unattended run); scripted input is.
  - `save.py` is implemented from verified `SLPS_008.58` disassembly; `--sav-cases` live test waits for the first
    in-game save fixture (no blank card save exists yet).
