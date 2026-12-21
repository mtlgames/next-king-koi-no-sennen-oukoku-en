# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started. Recon (phase 1) done 2026-12-22.
- **Done:**
  - Phase 0 (2026-12-22): repo wired (hooks, `rom.sha1` for all 3 tracks, `tools/sk.py`), tools fetched, guard blocks
    canary, emulator selfcheck and smoke pass.
  - Phase 1 (2026-12-22): complete RE notes in `docs/re/` (`disc.md`, `text.md`, `graphics.md`).
    - Confirmed no public English patch or prior RE docs exist.
    - Verified `.BIN` archive container (318 archives; `u32 (res_id<<16 | count)` + `u32 offsets[count]`).
    - Verified & tested Alfa System chunked LZSS decompressor (`SLPS_008.58` `0x80025ea0`, chunk loop `0x80026110`);
      7,061 compressed images across the disc, 100% exact decode on `DATATTL`, `DATAMAIN`, `DATAIT`, `DATAPRIN`.
    - Mapped EXE + 3 fixed overlay slots (`0x800a3000`, `0x800ca000`, `0x800e7000`) and dynamic heap start
      (`0x8001e7b4` -> `0x8001e268`).
    - Decoded the text engine (`0x80028a50`), byte classifier (`0x80028768`), all control codes `0x01..0x1f`
      (`0x80028498` / jump table `0x80010ac0`), mixed 2-byte Shift-JIS + 1-byte kana/ASCII modes, and both fonts
      (`DATA/DATAMAIN.BIN[0]` 12x12 kanji, `DATA/DATAMAIN.BIN[2]` 8x12 half-width ASCII/kana).
    - Inventoried all ~4,961 strings (~174 KB) across `SLPS_008.58` and `MOD/*.BIN` overlays.
    - Surveyed core UI graphics and `STR`/`XA`/`DA` media in `docs/re/graphics.md` (15 Japanese graphics rows
      including title menu, loading banner, calendars, 12 prince stat labels, and tournament season/title cards).
- **Known so far:**
  - `tools/build.py` unpacks and repacks byte-identical to all 3 dump tracks. Phase 3 only needs to turn that into a test.
  - Native 8x12 half-width ASCII rendering (`width_mode = 1`, ctrl `0x04`) already exists in the engine; lowercase
    `a..z` slots in `DATAMAIN[2]` currently hold voiced kana (`が..ぽ` / `ガ..ポ`).
  - `MOD/GAME.BIN` (Slot 1) ends at `0x800c912c`, leaving `0xed4` B before Slot 2 (`0x800ca000`); Slot 2/3 overlays
    have ~1 MB of heap headroom above `0x80102000`.
  - Official spellings from opening movie cards: Fennel, Anise, Chicory, Myeline, Rosemary, Cumin, Ginger, Coriander,
    Dill; name wall adds Chamomile, Caraway, Saffron.
  - Check `DA/E_SNG.WAV` (English?) vs `DA/E_SNG_J.WAV` (Japanese) during Phase 2/6.
- **Next:** phase 2 — build the debug tool (`scene_states.py regen tools/debug/scenes.tsv ...` + string viewer) and
  check mid-game/ending screens for any additional graphics text.
- **Open bugs:** none.
- **Waiting on the user:**
  - Windows Defender blocks the qa-2 PCSX-Redux fork (`Trojan:Script/Wacatac.C!ml`) here and in the sibling repos that
    use it. If you confirm it is a false positive, clear it and refetch with `tools/sk.py fetch_emu.py pcsx --force`
    for faster runs; until then this repo uses the upstream nightly (D7).
  - Keyboard input in the emulator's window is not verified (unattended run); scripted input is.
