# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release.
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
  - Phase 8 (2026-12-22):
    - Built `tools/tour.py` (EN + JP reference tours across all 26 `scenes.tsv` scenes plus 2x zoomed `_box.png` dialogue
      crops), `tools/tour_extra.py` (opening movie, Versus Mode, Before You Play, name-entry backspace/random),
      `tools/debug/textcover.lua` (overlay-aware tagged address hook matching `build/strings.tsv`, 6,177 rows / 6,054
      unique keys emitted by `tools/build.py`), and `docs/visual-qa-brief.md`.
    - Fixed real visual bugs caught by independent VQA (`vqa.py antigravity:gemini-helium-high`) and `inkbox.py`:
      - **Dialogue name plate:** widened `DATAMAIN.BIN[13]`'s baked gold frame from 80 px (`x=64..143`) to 144 px
        (`x=0..143`, `tools/gfx_labels.py` `name_plate()`, `tools/gfx.py` 1-byte LZSS pad tolerance) and aligned
        `tools/wider.py` (`x=0xA1, w=0x8E`) and `script/boxes_manual.tsv` (`142 px`), fixing overflow across all 43
        speaker names.
      - **Centred popup clearance:** moved `GAME.BIN` `0x800C3D04` from `y=-1` (centred) to `y=0x50` (80) so 3-row
        item-received popups clear the widened `y=144` name plate (`wend_14.png` / `wend_14_box.png`).
      - **Wedding credits centring:** patched `MOD/WEDD.BIN` `0x800CAC10` to return `0` (`tools/wider.py`), added
        `centre` on `WEDD_000000-000A40` (`script/boxes_manual.tsv`), and trimmed spaces in `fit.layout`; updated
        `tools/debug/scenes.tsv` and `tools/debug/warp.lua` to check untouched `0x800cabe4=0x21`. All 12 measured credit
        lines pass `inkbox.py --tol 8` (`work/qa/wedd_credits/f007500.png`, `f008000.png`).
      - **`TEST2_000790` orphan word:** broke cleanly into `Yes, sir!{nl}Shiba here, sir!`.
    - Verified `d_kozan`/`d_major` frame-1468 exception (pc `80000080`) when mashing happens identically on the original
      JP disc (`mash=0` tours cleanly on both). OCR backstop (`ocr_jp.py work/qa/tour`): 21/24 clean, only kept-JP logo
      (`title`/`title_all`, D5) and button punctuation (`battle`).
    - Verified `DATA_0.png` (16 px UV slices shown individually; `Mon` renders cleanly in `d_yosei.png`), `WEDD` credits
      centring, and ticked both in `docs/polish.md`. `scene_states.py regen`: 26/26 ok. `smoke`: ok.
      `qa_gate.py check work/qa/manifest.tsv work/qa/verdicts`: 45/45 ok (build SHA-1
      `F950B8813EFC12C04589D831EC2468558AE0EAE0`).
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
  - Phase 9 (2026-12-22): `tools/release.py --version 1.0` passes; `release/NextKing_EN_v1.0.zip` (xdelta + README) built,
    re-applied to the clean track 1 and audited (patch carries 15.8 MB of its own, limit 16; 14.9 MB is `OP.STR`).
    `tools/split.py` cuts the build back into the 3 tracks. Text coverage 6182/6182 (`tools/debug/cover.py`).
    Playtest fixes (`docs/bugs.md`): name-confirm freeze, SJIS credits, heap over English `GMAIN.BIN`, popup wraps.
  - 2026-12-25: human QA session (no reports). Replaying playtest `d` on the release build found the girls' house menu
    in Japanese: 22 lines behind the code of `GMAIN.BIN`/`GSUB.BIN` were never extracted (`docs/bugs.md`). Translated,
    1.0 rebuilt, all gates pass, text coverage 6204/6204 on that build. Run `cover.py` with 4 jobs: with 7, one
    emulator never started and four stalled (no text at fault, redrawn cleanly).
    Published as v1.0 the same day (D10).
- **Next:** player bug reports (GitHub issues). Optional, not gated: live save fixture + `tools/debug/save.py --sav-cases`
  (check memory card titles `SLPS_001940`/`SLPS_0019A8`), and see on screen the "fell by" stat message.
- **Open bugs:** GitHub #1, freeze on PSP (POPS) after the "t" of "Tell me your name, too.": name-entry init runs in that
  frame and had a load-delay bug at `0x800a7f30` (ten spaces written to `0x800c002c`), now fixed (`asm/title.asm`,
  `test_load_delay`). That this was the freeze is **not verified**: POPS can't run here, so it needs a retest on a PSP.
  None blocking otherwise. Direct `GSUB` warps (`d_kozan`/`d_major`) skip Name Entry so `{prince}` is blank on
  warped shots (live names `"Prince Thyme"` / `"Prince Oregano"` work cleanly in `wend_14.png`). No game-written `.mcd`
  save slot exists yet (`Continue -> Memory Card 1` shows `"There is no save data."`).
- **Waiting on the user:**
  - Release 1.1 (the #1 fix) is a candidate: every gate passes except the visual one, held by one sheet (`name_random`):
    the name grid's highlight covers two narrow characters, as in 1.0 (`docs/bugs.md`). Accept it for 1.1, or have it fixed?
    Then rerun `tools/release.py --version 1.1 --force` without `--skip-tour`. Publishing is a separate yes (D6, D10).
  - The final story review added 16 Minor wording notes; all ruled "kept" (`docs/polish.md`, 2026-12-22). Reopen any
    you want changed (the notes include Rosemary's frequent "honey"/"darling").
  - The ten ending movies have spoken Japanese and no text on screen (`docs/re/ending_voices.tsv`, a machine
    transcription). Subtitles burned into the video would put more of the game's own footage into the patch than the
    16 MB limit allows. May the limit be raised for them? Default until then: no subtitles.
  - Windows Defender blocks the qa-2 PCSX-Redux fork (`Trojan:Script/Wacatac.C!ml`) here and in the sibling repos that
    use it. If you confirm it is a false positive, clear it and refetch with `tools/sk.py fetch_emu.py pcsx --force`
    for faster runs; until then this repo uses the upstream nightly (D7).
  - Keyboard input in the emulator's window is not verified (unattended run); scripted input is.
  - `save.py` is implemented from verified `SLPS_008.58` disassembly; `--sav-cases` live test waits for the first
    in-game save fixture (no blank card save exists yet).
