# Translator brief - Next King: Koi no Sennen Oukoku (PS1, 1997)

You translate part of the Japanese script into English for a fan patch. The game is a comic fantasy dating sim played as
a board game: four princes spend a year courting twelve herb-named girls, whose votes choose the next king.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents. Edit nothing but your own `.out.tsv` files.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.

## Read first
1. `docs/style-reference.md` - character voices and example pairs. Match these voices.
2. `docs/synopsis.md` - plot, who is who, late reveals. Never give a reveal away early.
3. `build/terms_<batch>.txt` - binding glossary rows for this batch (`glossary.md` has the rulings and the full table).

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker (scene)<TAB>box<TAB><TAB>Japanese`. Speaker labels were made by reading, not proven: trust the text over
the label. The box is `group WIDTHpx xROWS`: letters average 6 px, so 240px is about 40 characters a row.
- `/` marks where the Japanese broke its lines. In speech, do NOT write `/` or `{nl}`: the build wraps your English by
  itself. Write each page as one paragraph.
- Where the Japanese shows `{nl}`, it is a menu or a fixed layout: keep the same number of `{nl}` in the same places.
- Lines are in code order: usually story order, often a list of alternatives for one situation (four greetings, three
  refusals). Make alternatives sound different from each other.

## Codes
| Code | Meaning |
|---|---|
| `{wait}{page}` | the player presses a button, then a new page starts. A page holds 3 rows (about 115 characters in a 240px box). Add `{wait}{page}` at a sentence break when the English is longer; you may also merge short pages |
| leading and trailing codes (`{page}`, `{delay:14}`, `{wait}` ..) | keep exactly: the text must start and end with the same codes as the Japanese |
| `{choice}` `{cx:02}` `{color:01}` `{delay:00}` `{c10:3C}` | keep all, in place |
| `{prince}` `{c16:00}` `{c16:01}` `{c16:04}` `{c16:0A}` `{c16:0D}` | a prince's name (Basil): write `Prince {c16:04}` |
| `{c16:03}` `{c16:05}` `{c16:08}` `{c16:09}` `{c16:0B}` `{c16:0C}` `{c16:0F}` | a girl's name (Chicory): `{c16:0B}さん` is `{c16:0B}-san` |
| `{c16:02}` place, `{c16:06}` stat (Courage), `{c16:07}` a prince's nickname, `{c16:0E}` item | an item name can be singular or plural: put it in quotes, no a/an before it |
| `{str}` `{c14}` | a name, item, place or number filled in: judge from the sentence |
| `{int:00}` `{idxint:02}` | a number: never add st/nd/rd/th or a bare plural "s" that breaks at 1 ("Points: {int:00}") |

Every placeholder of the Japanese must appear in the English as often as in the Japanese. The check tells you.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Straight quotes and ASCII, plus `…` and `♥` (both exist in the font).
Use `…`, not `...`. The heart stays where the Japanese has it.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run a line against its box: `python -X utf8 tools/batches.py fit "text" --id <ID>`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Keep the speaker audible: see the voice table. Register markers (じゃ, ぜ, わよ, ございます, ですゾ) must turn into English
  devices, not vanish. A line any speaker could have said is a mistake.
- Names and terms exactly as in the glossary. Never abbreviate to fit. If a line can't fit its box without losing
  meaning, write the best fitting version and report `LONG: id - what is lost`: the box can often be widened.
- Honorifics stay: -san, -chan, -kun after a name; 王子様 and 王子 become "Prince". A placeholder name takes them too.
- Don't add "the" before an item placeholder, and don't write "a/an" before any placeholder.
- The girls are adults or teens in a 1997 comedy: keep flirting and innuendo at the level of the Japanese, no stronger.

- An item in a placeholder may be plural ("Red Shoes", "Spirit Dice") or a mass noun: no "it is"/"this" that points back
  at it; write "that present", "the gift", or rephrase.
- A trailing space in the Japanese must stay; if your file tool strips it, report `SPACE: id` and go on.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`,
`SPEAKER: id - who it really is`.
