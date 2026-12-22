# Polish list

Minor findings of the reviews, for one pass before release. Tick a line as `[x]` with `fixed` or `waived: reason`.
`qa_gate.py check ... --polish docs/polish.md` and the release fail while a line is open.

## Story pass
- [ ] `WEND_000F90` - `お安くないわねぇ…` (teasing that the prince and visitor have something going on) - Slightly generic phrasing ("ladies' man") compared with the sharper nuance of Angelica catching him in a cozy moment - `Well, well, getting cozy, are we…?`
- [ ] `WEND_0010EC` - `お兄ちゃんたら/なかなか 隅に置けないわね` (impressed, cheeky tease) - "you sly dog, you!" sounds a bit folksy/older rather than a chirpy kid sister - `Ooh, big brother, I didn't know you had it in you!`
- [ ] `WEND_003254` - `こんけれは` / `こないなら` (`こなけれは`, "if you do not come" in Nigella's misspelled letter) - `kum` reads like unintentional crude slang in English, distracting from the goofy kid-letter misspelling - `If by sum chanse you do not com, say gudby to the life of Kween Alkanet!`
- [ ] `WEND_003428` / `WEND_00343C` - `お嬢様の病を 治したくば…` / `ダンデライオン家に…` (Hyssop ransom letter sentence split across two boxes) - Both the end of `WEND_003428` and the start of `WEND_00343C` carry ellipses, doubling the pause visually - Drop the leading `…` on `WEND_00343C` (keep only the trailing `…` on `WEND_003428`).
- [ ] `WEND_00343C` / `WEND_0037C4` / `WEND_003864` - `『楽園の小枝』` inside Hyssop's quoted ransom letters - Nested double quotes (`"…the "Twig of Paradise"…"`) make it look like the letter quote closes early; note the glossary maps `『』` to `"..."`, so this may be intentional repo-wide - If nested quotes are allowed in letters, use `'Twig of Paradise'`.
- [ ] `WEND_003B50` / `WEND_003BA8` - `あ〜あ…` (exasperated sigh at Anise hopping on the roof again) - "Oh, dear…" sounds slightly matronly for chirpy kid-sister Angelica - `Ugh… She's going hoppity-hop again!` / `Ugh… Not again! There she goes, hoppity-hop!`
- [ ] `WEND_007FE0` - `自分なりの答を 捜すがよかろうぞ` (closing line of Henry's sincere "two kinds of happiness" speech) - The final `eh?` is gentle and in-character, though slightly jaunty on the chapter's quietest sincere beat - Optional polish: `There's time yet before the election, so take it slowly, and find an answer of your own.`

## Phase 6 review
- [ ] `GAME_002720`, `GAME_002814`, `GAME_003718` - shortened for tight boxes ("Fortune-Teller's Child", "Tamer's Daughter", "Valued") - widen the profile and item-kind windows if the layout allows (D4), else waive.
- [x] `gfx/out/DATA_0.png` - fixed/verified: 16 px UV slices shown one at a time inside the calendar oval; `Mon` renders cleanly centered with margins in `d_yosei.png`.
- [ ] `GSUB_00376C` - has a `{page}` where the Japanese only waits - check in the game.
- [ ] `WEND_00865C` - `お手ッ!!`, a command in Dill's queen voice - "Gimme your paw!!" may be too soft - `Paw!!`
- [ ] `FINAL_001048` - `無責人間`, Saffron's word mashup - "totally irresponsible" drops the malapropism - `un-responsible-person`
- [ ] `FINAL_001C1C` - `ミノネットでーす！` - "Mignonetteee" stretches a silent e - `Mignonette, heeere!`
- [ ] `FINAL_001820`, `FINAL_001520` - lines shared with Caraway, who avoids contractions - `Let us begin as friends.` / `I am sorry!`, if they still suit the other voices.
- [x] `WEDD_000080`..`WEDD_0009B4` - fixed: `MOD/WEDD.BIN` `0x800cac10` returns `0` (`tools/wider.py`), `WEDD_000000-000A40` uses `centre` (`script/boxes_manual.tsv`), and `fit.layout` trims leading/trailing spaces on centred lines. All 12 measured credit lines pass `inkbox.py --tol 8` (`work/qa/wedd_credits/f007500.png`, `f008000.png`).
- [x] `WEND_001C98` - waived: the code gives the line to Chamomile, who quotes Saffron's fortune; the English says so.
- [x] `GMAIN_01746C` - waived: "have {c14} heart and soul" is the idiom, no possessive is missing.
- [x] `GMAIN_012964` - waived: the review wanted a remark on Anise's bust made plainer. Anise is 16 and Ginger 13, so the mild wording stays (D9).
