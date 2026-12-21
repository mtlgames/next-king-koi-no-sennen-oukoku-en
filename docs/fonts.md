# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/helvR12.bdf` | Adobe Helvetica 12 px (75 dpi), X.Org `font-adobe-75dpi` | Adobe/DEC notice, `fonts/helvR12-COPYING.txt`: use, copy, modify, distribute without fee, keep the notice in the documentation | yes; the notice goes into the release README | all English text (`tools/en.py`, `asm/vwf.asm`) | backquote one row lower, glyphs as wide as their advance widened by 1 px, `…` and `♥` drawn for this project |
