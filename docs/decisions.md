# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D6 and D8 come from the owner's harness prompt; D7 and D9 were made by the agent and are the owner's to overrule.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-22 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first) |
| D2 | 2026-12-22 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-22 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-22 | Abbreviations | engine work first (default), abbreviate | Default: engine work first |
| D5 | 2026-12-22 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version |
| D6 | 2026-12-22 | Specs and plans | need approval, pre-approved | Pre-approved; keep going through checkpoints. Never `gh release create`, never change the repo's visibility |
| D7 | 2026-12-22 | Emulator build | qa-2 fork (fetch_emu.py default), upstream nightly | Upstream nightly build 1047: Windows Defender blocks qa-2's `pcsx-redux.exe` as `Trojan:Script/Wacatac.C!ml`. Probably a false positive, but clearing it is the owner's call. Costs speed, and Lua hooks need `--debugger` |
| D8 | 2026-12-22 | Review agent | any `agent:model:effort` | `antigravity:gemini-helium-high` |
| D9 | 2026-12-22 | Bust joke in `GMAIN_012964` (Ginger, 13, about Anise, 16) | restore it plainly (phase 6 review), keep it mild | Keep it mild: both are minors. Made by the agent; the owner's to overrule |
| D10 | 2026-12-25 | Publish 1.0 and make the repo public | publish, hold | Publish both, after the owner's QA session. For 1.0 only: D6 still holds for later releases |
| D11 | 2026-12-29 | Name-entry grid: the 8 px highlight also covers the next narrow character (on `(` it covers `)`) | accept, fix it | Accept: cosmetic, same in 1.0, and a fix means changing the name-entry code again |
| D12 | 2026-12-29 | Publish 1.1 (the #1 fix) | publish, hold | Publish, with notes saying the PSP freeze fix is not confirmed on a PSP. For 1.1 only: D6 still holds for later releases |
