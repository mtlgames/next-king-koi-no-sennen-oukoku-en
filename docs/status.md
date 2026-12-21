# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started. Setup (phase 0) done 2026-12-22.
- **Done:** repo wired (hooks, `rom.sha1` for all 3 tracks, `tools/sk.py`), tools fetched, Claude Code guard blocks the
  canary, emulator selfcheck passes on the original disc (`--frames 4300 --mash-key circle`), smoke passes on the build.
- **Known so far:**
  - `tools/build.py` unpacks and repacks with no edits; the result was compared byte for byte with the dump (all 3
    tracks) and is identical. Phase 3 only has to turn that comparison into a test.
  - The disc holds 372 plain files in `work/tree/` (BATTLE, DATA, FACE, MAP, MM, MOD, ROOM, SOUND, DA).
  - Two CD audio songs (`E_SNG`, `E_SNG_J`).
  - The opening movie has text in its frames: the pink prologue, and character profile and name cards (phase 1 survey).
    Its cards give the official spellings: Fennel, Anise, Chicory, Myeline, Rosemary, Cumin, Ginger, Coriander, Dill;
    the name wall adds Chamomile, Caraway, Saffron.
  - Title menu (graphics): シナリオモード, たいせんモード, ゲームのつづき, ゲームのまえに.
- **Next:** phase 1.
- **Open bugs:** none.
- **Waiting on the user:**
  - Windows Defender blocks the qa-2 PCSX-Redux fork (`Trojan:Script/Wacatac.C!ml`) here and in the sibling repos that
    use it. If you confirm it is a false positive, clear it and refetch with `tools/sk.py fetch_emu.py pcsx --force`
    for faster runs; until then this repo uses the upstream nightly (D7).
  - Keyboard input in the emulator's window is not verified (unattended run); scripted input is.
