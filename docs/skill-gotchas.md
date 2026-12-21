# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `setup.md`: Windows Defender flagged PCSX-Redux qa-2's `pcsx-redux.exe` (`Trojan:Script/Wacatac.C!ml`) on 2026-12-22, after several clean runs; it came right after a script posted key messages to its window. `fetch_emu.py` can't pin an upstream nightly on Windows, so build 1047 was downloaded from its distrib.app URL by hand.
- `setup.md`: `pcsx-redux.exe` only launches `pcsx-redux.main`; stopping the launcher's PID leaves the emulator running.
- `setup.md`: `--selfcheck` with the default start press fails on a game whose opening movie is skipped by circle only: pass `--mash-key circle` and a `--frames` inside the movie.
- `references/emulator-qa.md` §PCSX-Redux: `L.shot(name)` writes the filename literally without adding `.png` if omitted; pass `foo.png`.
- `references/emulator-qa.md` §PCSX-Redux: `emu.py` reports `shots 0` for screenshots saved via `L.shot()` inside Lua (only counts `--shot-every`/`--shots`).
