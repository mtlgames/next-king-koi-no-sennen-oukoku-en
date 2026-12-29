# Bugs

Playtest findings (phase 9, 2026-12-22) and their rulings. `[x]` = fixed or ruled.

- [x] fixed: New Game froze after the final name-entry confirm (`asm/title.asm` suffix patch dropped `sw ra`/`sw s2`; test `test_suffix_patch_keeps_saves`).
- [x] fixed: credits song titles, copyright and `・` separators were never extracted and drew flush left.
- [x] fixed: girls' profiles - long nickname wrapped to a lone "r"; family labels ran under the ribbon.
- [x] fixed: "Before You Play" wedding question wrapped into the name line; "With-It Princes" label.
- [x] fixed: garbled text boxes in dice rolls / AI turns - the heap at `0x80102000` overwrote the end of the English `GMAIN.BIN` (moved to `0x80105000`).
- [x] fixed: item-received popups and the "stat went down" message wrapped mid-word (popup 124 -> 148 px; "fell by").
- [x] fixed (2026-12-25): the menu at every girl's house ("Give a Gift / Invite to Adventure / Bye, See You!") and 20 more lines were Japanese. They sit behind the code in `GMAIN.BIN` and `GSUB.BIN`, which `tools/extract.py` never scanned, so text coverage could not see them (test `test_no_text_missed_behind_code`). The similar lines at the end of `GAME.BIN` are leftovers in work buffers, never drawn.
- [x] known, kept: name-entry grid up/down move by pixel position, so some presses do nothing, and the cursor can rest on the blank cell after `-`. Every character is reachable with left/right. The grid is the engine's own menu cursor.
- [x] known, kept for 1.1 as in 1.0 (agent's call, 2026-12-29; the owner's to overrule): the name grid's highlight is 8 px wide, so on a narrow character it also covers the next one (on `(` it covers `)`). The typed letter shows in the name box, and backspace undoes it.
- [x] fixed, not confirmed on a PSP (GitHub #1): POPS freezes after the "t" of "Tell me your name, too."; load-delay bug in the name-entry init (test `test_load_delay`).
- [x] known, kept: backspace and confirm on the name grid are `<` and `^`, as in the Japanese (`◁` `△`-style symbols, no labels).
- [x] waived: battle messages pad one-digit numbers (`{int:02}`, the game's own format) and name enemies without an article.
- [x] not ours: empty name plate on narration, black screen after the warped intro, `d_kozan` "Sally Forth" exception: identical on the Japanese disc.
