# Next King: Koi no Sennen Oukoku (PS1) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `tools/sk.py SCRIPT ARGS` runs any of its scripts from the repo root; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`  -> build/next-king_en.cue + .bin (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (every test; the pre-commit hook runs this)
- Width gate: `python -X utf8 tools/fit.py [ID...]`  (with ids: the string's box and wrapped English)
- Smoke:    `python -X utf8 tools/sk.py emu.py build/next-king_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Release:  `python -X utf8 tools/release.py --version X.Y` (written in phase 9; patch + verify; never publish without the user)
- Clone setup: `git config core.hooksPath tools/hooks`

## Paths
- Original disc: `rom/` (gitignored; 3 tracks, SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Unpacked: `work/tree/`, `work/layout.xml`.
- Tools, all gitignored, version and URL in each `SOURCE.txt`: `tools/pcsx/` (upstream PCSX-Redux nightly build 1047, not the qa fork: D7), `tools/bios/scph5500.bin`, `tools/mkpsxiso/` (v2.30), `tools/armips/` (v0.11.0), `tools/xdelta3/` (v3.1.0).
- Savestates: `work/states/`. Text: `script/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the plugin's `translate-retro-game:<type>` agents (translator, reviewer, visual-qa, playtester, graphics), never general-purpose. Independent reviews: `review_agent.py` with the agent in D8.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce, fix, commit with `Fixes #N`, update `docs/status.md`.
- Input: circle confirms and skips the opening movie; start does nothing there. The title menu is up ~900 frames after the skip.
- Upstream PCSX-Redux needs `--debugger` for Lua exec/read/write hooks.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
