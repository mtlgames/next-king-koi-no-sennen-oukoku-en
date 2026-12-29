# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `setup.md`: Windows Defender flagged PCSX-Redux qa-2's `pcsx-redux.exe` (`Trojan:Script/Wacatac.C!ml`) on 2026-12-22, after several clean runs; it came right after a script posted key messages to its window. `fetch_emu.py` can't pin an upstream nightly on Windows, so build 1047 was downloaded from its distrib.app URL by hand.
- `references/translation.md`: a speaker map guessed from the text named the wrong character for 30 lines, many then written in that voice, and per-batch and story reviews passed them. When the game's speech call takes a speaker number, prove the map from the code before translating (`tools/debug/speakers.py`).
- `setup.md`: `pcsx-redux.exe` only launches `pcsx-redux.main`; stopping the launcher's PID leaves the emulator running.
- `setup.md`: `--selfcheck` with the default start press fails on a game whose opening movie is skipped by circle only: pass `--mash-key circle` and a `--frames` inside the movie.
- `references/emulator-qa.md` §PCSX-Redux: `L.shot(name)` writes the filename literally without adding `.png` if omitted; pass `foo.png`.
- `references/emulator-qa.md` §PCSX-Redux: `emu.py` reports `shots 0` for screenshots saved via `L.shot()` inside Lua (only counts `--shot-every`/`--shots`).
- `references/emulator-qa.md` §PCSX-Redux: upstream PCSX-Redux `--debugger` stalled CD loading on `gmain` (`textcover.lua` worked on `test2` in 20 s, then hung on `gmain` > 3.5 min).
- `references/pipeline.md` §Extract: PS1 overlays can keep strings behind `.text`, between tables. "Ranges fully covered" and `textcover.py` only see the ranges the extractor lists, so test the reverse too: every `lui`+`addiu` target outside the code that decodes as Japanese must be an entry (22 lines and a core menu were missed here).
- `references/human-qa.md` §Start a session: with `--hook`, PCSX-Redux runs its debugger at 4-20 fps in this game's main scenes; play without the hook and find the strings from the shot.
- `references/emulator-qa.md` §Visual QA: `qa_gate.py init` defaults to `--glob '*sheet*.png'`; pass `--glob '*.png'` when sheets are named `<scene>.png`.
- `references/emulator-qa.md` §Visual QA: `vqa.py` does not auto-zoom 640×480 2×2 sheets once paired beside their JP twin (1280×480); add zoomed 2× bottom text-box crops (`<scene>_box.png`) for readable dialogue verdicts.
- `references/platform-ps1.md` §load delay: `armips -erroronwarning` also misses a load just before a patch's first instruction (original `lw v0`, patched `addiu a0, v0`). Scan the assembled binary against the original instead (`test_load_delay` in `tests/test_english.py`).
