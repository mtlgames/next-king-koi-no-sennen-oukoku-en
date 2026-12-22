# Polish list

Minor findings of the reviews, for one pass before release. Tick a line as `[x]` with `fixed` or `waived: reason`.
`qa_gate.py check ... --polish docs/polish.md` and the release fail while a line is open.

## Story pass
- [x] `WEND_000F90` - fixed: "Well, well, getting cozy, are we…?"
- [x] `WEND_0010EC` - fixed: "Ooh, big brother, I didn't know you had it in you!"
- [x] `WEND_003254` - fixed: "kum" spelling in Nigella's letter now "com".
- [x] `WEND_003428` / `WEND_00343C` - fixed: second box no longer starts with `…`.
- [x] `WEND_00343C` / `WEND_0037C4` / `WEND_003864` - fixed: `'Twig of Paradise'` inside the quoted letters.
- [x] `WEND_003B50` / `WEND_003BA8` - fixed: "Ugh…" for Angelica.
- [x] `WEND_007FE0` - fixed: final "eh?" dropped.

## Phase 6 review
- [x] `GAME_002720` - fixed: "Diviner's Daughter". `GAME_002814` - waived: "Tamer's Daughter" ("Monster Tamer's Daughter" is over 126 px).
- [x] `GAME_003718` - waived: "Key Item" is 50 px in a 48 px window; "Valued" reads well and widening needs new window code.
- [x] `gfx/out/DATA_0.png` - fixed/verified: 16 px UV slices shown one at a time inside the calendar oval; `Mon` renders cleanly centered with margins in `d_yosei.png`.
- [x] `GSUB_00376C` - waived: `{wait}{page}` is the game's own new-page sequence (446 uses in the Japanese): one press, then the item name on a fresh page.
- [x] `WEND_00865C` - fixed: "Paw!!" (and the GMAIN copy).
- [x] `FINAL_001048` - fixed: "irresponsi-person".
- [x] `FINAL_001C1C` - fixed: "Mignonette! Hellooo!" (and the GMAIN copy).
- [x] `FINAL_001820`, `FINAL_001520` - waived: each line is shared by many speakers; the review agent prefers "Let's" / "I'm".
- [x] `WEDD_000080`..`WEDD_0009B4` - fixed: `MOD/WEDD.BIN` `0x800cac10` returns `0` (`tools/wider.py`), `WEDD_000000-000A40` uses `centre` (`script/boxes_manual.tsv`), and `fit.layout` trims leading/trailing spaces on centred lines. All 12 measured credit lines pass `inkbox.py --tol 8` (`work/qa/wedd_credits/f007500.png`, `f008000.png`).
- [x] `WEND_001C98` - waived: the code gives the line to Chamomile, who quotes Saffron's fortune; the English says so.
- [x] `GMAIN_01746C` - waived: "have {c14} heart and soul" is the idiom, no possessive is missing.
- [x] `GMAIN_012964` - waived: the review wanted a remark on Anise's bust made plainer. Anise is 16 and Ginger 13, so the mild wording stays (D9).
