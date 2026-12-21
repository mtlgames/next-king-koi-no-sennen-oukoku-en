# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build, not started. Debug tool (phase 2) done 2026-12-22.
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
- **Known so far:**
  - `tools/build.py` unpacks and repacks byte-identical to all 3 dump tracks. Phase 3 only needs to turn that into a test.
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
- **Next:** phase 3 — turn `tools/build.py` identity repack into a test in `tools/check.py` and confirm byte-identical
  output against `rom.sha1`.
- **Open bugs:** none.
- **Waiting on the user:**
  - Windows Defender blocks the qa-2 PCSX-Redux fork (`Trojan:Script/Wacatac.C!ml`) here and in the sibling repos that
    use it. If you confirm it is a false positive, clear it and refetch with `tools/sk.py fetch_emu.py pcsx --force`
    for faster runs; until then this repo uses the upstream nightly (D7).
  - Keyboard input in the emulator's window is not verified (unattended run); scripted input is.
  - `save.py` is implemented from verified `SLPS_008.58` disassembly; `--sav-cases` live test waits for the first
    in-game save fixture (no blank card save exists yet).
