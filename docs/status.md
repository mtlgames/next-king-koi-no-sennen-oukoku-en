# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check. The English is in and builds; the Latin name entry is the open job.
- **Done:**
  - Phases 0 to 3 (2026-12-22): repo wired, tools fetched, RE notes (`docs/re/`), debug tool (`tools/debug/`: `warp.lua`,
    `scenes.tsv` with 26 scenes, `strview.lua`, `save.py`), byte-identical repack (`tests/test_identity.py`).
  - Phase 4: `tools/extract.py` + `tools/codec.py`; 7,870 entries in `script/*.json`, round trip byte-exact.
  - Phase 5: proportional font, dictionary, relocation, width gate, all in `docs/re/english.md`.
  - Phase 6 (2026-12-22):
    - All 6,197 strings that need a translation have one, except the name entry (below). 61 batches translated, each
      reviewed by the review agent, fixes judged and applied (`work/review/fix_*.tsv`, `work/review/apply/`).
    - Story pass: 19 chapters reviewed, fixes applied, verdicts in `work/qa/story/verdicts/`.
    - Graphics text: every row of `docs/re/graphics.md` redrawn (`tools/gfx.py`, `tools/gfx_labels.py`), all image chunks
      swept for leftovers. The logo stays Japanese (D5).
    - Opening movie: prologue, voice credits and profile taglines in English (`tools/movie.py`).
    - Everything fits: the longest GSUB strings are kept in the font file ("spilled", `docs/re/english.md`).
    - The build boots, 26/26 scenes load, spilled strings verified in the test room.
    - Phase review fixes: speakers proven from the code (`tools/debug/speakers.py`, in the tests) and 20-odd lines that
      were in the wrong girl's voice rewritten; scoreboard header aligned; `docs/polish.md` holds the open Minor findings.
- **Known so far:**
  - Keep `work/tree/` and `work/layout.xml` as the clean unpack; the build stages changed files in `work/build/`.
  - `script/dict.txt` was built from the text before the review fixes. If the build runs out of spill slots, run
    `tools/en.py dict` (35 s) first.
  - `BTL.BIN` (`0x800eab14`) and `TEST2.BIN` (`0x800cabdc`) are developer menus left in the retail game.
  - `GAME.BIN` table[3] and table[8] are empty stubs. `GAME.BIN` ends at `0x800c912c`, slot 2 starts at `0x800ca000`.
  - Official spellings from the opening: Fennel, Anise, Chicory, Myeline, Rosemary, Cumin, Ginger, Coriander, Dill,
    Chamomile, Caraway, Saffron.
  - 26 `unreferenced_text` strings (no reference in their file) are written in place when they fit, else stay Japanese.
- **Next:** phase 7.
  1. Latin name entry: grid, random names, default princes' names, colours. Notes in `docs/re/english.md`, Hazards.
     `batches.py lint` lists the 88 strings and fails until each has English or a `script/keep_jp.txt` line with a reason.
     Then `en.encode` must not be used for strings that go into the name buffer.
  2. The one-command check: phase 7's `check` in `docs/status.json` has `batches.py lint` and `tools/check.py`; add
     `romdiff.py` on the build's `build/*.writes.txt`.
  3. Phase 8, look at in-game: `GAME_000EB4..000ECC` (verbs put into a template), `GAME_0041C4`/`0041E8` (`{str}` taken to be
     "tournament" or "adventure"), `FINAL_000B84`/`000C10` (Coriander's ballots), the memory card titles, the tournament
     scoreboard (the `yaroh` warp stalls before the matches, in the original too; cause not traced).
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
