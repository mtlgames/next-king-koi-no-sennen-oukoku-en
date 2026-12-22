# Next King: Koi no Sennen Oukoku English translation

Unofficial English fan translation of **Next King: Koi no Sennen Oukoku** (PlayStation, Bandai, 1997): the source text and tools
that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | Translated |
| Menus, items, skills, system messages | Translated |
| Title screen and graphics with text | Translated (the Japanese logo is kept) |
| Name entry | Translated (Latin letters) |
| Opening movie | English captions |
| Voice acting, the ten ending movies | Left in Japanese, no subtitles |

Known issues: see [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | unittest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/next-king-koi-no-sennen-oukoku-en
cd next-king-koi-no-sennen-oukoku-en
# copy your dump (Genteiban, 3 .bin tracks + .cue) to rom/ under the names listed in rom.sha1
#   (track 1: 543643632 bytes, SHA-1 fff25e184d34fbab704d8bd2e49481f05a51e2c4; the build refuses any other dump)
# unpack mkpsxiso v2.30 for Windows (github.com/Lameguy64/mkpsxiso) into tools/mkpsxiso/
python -X utf8 tools/build.py                          # -> build/next-king_en.cue + .bin
python -X utf8 tools/check.py                          # tests
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` belongs to its owners and is included only so
the translation can be checked against it. Next King: Koi no Sennen Oukoku is (c) PLEX, Bandai and MARS 1997; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
