# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator.
- **Done:**
  - Phases 0 to 3 (2026-12-22): repo wired, tools fetched, RE notes (`docs/re/`), debug tool (`tools/debug/`: `warp.lua`,
    `scenes.tsv` with 26 scenes, `strview.lua`, `save.py`), byte-identical repack (`tests/test_identity.py`).
  - Phase 4: `tools/extract.py` + `tools/codec.py`; 7,870 entries in `script/*.json`, round trip byte-exact.
  - Phase 5: proportional font, dictionary, relocation, width gate, all in `docs/re/english.md`.
  - Phase 6 (2026-12-22):
    - All 6,197 strings that need a translation have one, except the name entry (done in phase 7). 61 batches translated,
      each reviewed by the review agent, fixes judged and applied (`work/review/fix_*.tsv`, `work/review/apply/`).
    - Story pass: 19 chapters reviewed, fixes applied, verdicts in `work/qa/story/verdicts/`.
    - Graphics text: every row of `docs/re/graphics.md` redrawn (`tools/gfx.py`, `tools/gfx_labels.py`), all image chunks
      swept for leftovers. The logo stays Japanese (D5).
    - Opening movie: prologue, voice credits and profile taglines in English (`tools/movie.py`).
    - Everything fits: the longest GSUB strings are kept in the font file ("spilled", `docs/re/english.md`).
    - The build boots, 26/26 scenes load, spilled strings verified in the test room.
    - Phase review fixes: speakers proven from the code (`tools/debug/speakers.py`, in the tests) and 20-odd lines that
      were in the wrong girl's voice rewritten; scoreboard header aligned; `docs/polish.md` holds the open Minor findings.
  - Phase 7 (2026-12-22):
    - Latin ASCII name entry (`asm/title.asm`, `asm/vwf.asm` `sub_enter`, `en.RAW_ASCII_IDS`, `en.ASM_OWNED_IDS`): up to
      10 typed ASCII chars (12 with random suffix), capped to `MAX_PX = 60` Helvetica 12 pixels (matching `tools/fit.py`
      `INSERTS["prince"]`/`c14`/`C16_PRINCE` and 64 px confirm-screen label spacing). Rapid typing measures a shadow
      buffer at `$s2 + 0x2c`; `suffix_trim_px` trims duplicate-name bases so `base[:s0] + suffix <= 12 B` and `<= 60 px`;
      confirm-screen labels stay at original `72 px` (`0x48`) width so adjacent 60 px names keep >= 4 px gap.
    - All 86 name/suffix/color/month strings translated in `script/title.json`; `TITLE_001018` (unreachable after
      `asm/title.asm` replaced its caller at `0x800a7f34`) and `TITLE_001030` (replaced by `GRID_ASCII`) listed in
      `script/keep_jp.txt`. `batches.py lint`: 6,197 entries, 0 problems.
    - Verified in cold-boot runs (`work/qa/name_pxcap`, `work/qa/name_confirm4`, `work/qa/nc_visual`, `work/qa/nc_probe3`):
      `AWWWW` (53 px) rejects 5th/6th `W` (64 px > 60) and accepts `i` (56 px); `ABCDEttT` (59 px) auto-jumps cursor to
      `^`, renders cleanly beside `Oregano` / `Basil` / `Mugwort` on the confirm screen, and trims duplicate suffix `tto`
      to `ABCDEtto` (58 px).
    - `tools/romcheck.py` (in `tests/test_english.py`): runs `romdiff.py` across 22 modified / 23 target binaries,
      17,616 writes, and the `asm/vwf.asm` + `asm/title.asm` ranges. `tools/check.py` (runs `batches.py lint` + all 14
      unit tests): OK. Smoke test passes.
- **Known so far:**
  - Keep `work/tree/` and `work/layout.xml` as the clean unpack; the build stages changed files in `work/build/`.
  - `script/dict.txt` was built from the text before the review fixes. If the build runs out of spill slots, run
    `tools/en.py dict` (35 s) first.
  - `BTL.BIN` (`0x800eab14`) and `TEST2.BIN` (`0x800cabdc`) are developer menus left in the retail game.
  - `GAME.BIN` table[3] and table[8] are empty stubs. `GAME.BIN` ends at `0x800c912c`, slot 2 starts at `0x800ca000`.
  - Official spellings from the opening: Fennel, Anise, Chicory, Myeline, Rosemary, Cumin, Ginger, Coriander, Dill,
    Chamomile, Caraway, Saffron.
  - 26 `unreferenced_text` strings (no reference in their file) are written in place when they fit, else stay Japanese
    (11 skipped as oversized, logged by `tools/insert.py`).
- **Next:** phase 8 (QA in the emulator).
  1. Run scene tours, dialogue box crops (`--zoom 2`), graphics-text cold-boot shots, `inkbox.py`, stress saves,
     `textcover.py`, and visual-QA verdicts (`vqa.py` + `qa_gate.py`).
  2. Look at in-game: `GAME_000EB4..000ECC` (verbs put into a template), `GAME_0041C4`/`0041E8` (`{str}` taken to be
     "tournament" or "adventure"), `FINAL_000B84`/`000C10` (Coriander's ballots), the memory card titles, the tournament
     scoreboard (the `yaroh` warp stalls before the matches, in the original too; cause not traced), name-entry backspace
     (`<`), random names/suffixes, Versus Mode colours/durations, and save/reload round-trip.
  3. Minor visual note from phase 7: on `TITLE_0007F0`, the fixed-width pink `{choice}` cursor shifts slightly relative
     to proportional letters; check in phase 8 visual QA whether to keep or pad.
- **Open bugs:** none known. No name-entry screen and no save has been tested with the English build yet.
- **Waiting on the user:**
  - The ten ending movies have spoken Japanese and no text on screen (`docs/re/ending_voices.tsv`, a machine
    transcription). Subtitles burned into the video would put more of the game's own footage into the patch than the
    16 MB limit allows. May the limit be raised for them? Default until then: no subtitles.
  - Windows Defender blocks the qa-2 PCSX-Redux fork (`Trojan:Script/Wacatac.C!ml`) here and in the sibling repos that
    use it. If you confirm it is a false positive, clear it and refetch with `tools/sk.py fetch_emu.py pcsx --force`
    for faster runs; until then this repo uses the upstream nightly (D7).
  - Keyboard input in the emulator's window is not verified (unattended run); scripted input is.
  - `save.py` is implemented from verified `SLPS_008.58` disassembly; `--sav-cases` live test waits for the first
    in-game save fixture (no blank card save exists yet).
