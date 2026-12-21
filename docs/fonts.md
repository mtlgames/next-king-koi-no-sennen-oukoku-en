# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/helvR12.bdf` | Adobe Helvetica 12 px (75 dpi), X.Org `font-adobe-75dpi` | Adobe/DEC notice, `fonts/helvR12-COPYING.txt`: use, copy, modify, distribute without fee, keep the notice in the documentation | yes; the notice goes into the release README | all English text (`tools/en.py`, `asm/vwf.asm`) | backquote one row lower, glyphs as wide as their advance widened by 1 px, `…` and `♥` drawn for this project |
| `fonts/Baloo2.ttf` | Baloo 2, Google Fonts (`EkType/Baloo2`) | SIL OFL 1.1, `fonts/Baloo2-OFL.txt` | yes, as pixels in the graphics | menu and HUD graphics (`tools/gfx_labels.py`) | rendered to pixels |
| `fonts/PatrickHand.ttf` | Patrick Hand, Google Fonts (Patrick Wagesreiter) | SIL OFL 1.1, `fonts/PatrickHand-OFL.txt` | yes, as pixels in the graphics | loading screen (`tools/gfx_labels.py`) | rendered to pixels |
| `fonts/GoudyBookletter1911.ttf` | Goudy Bookletter 1911, Google Fonts (Barry Schwartz) | SIL OFL 1.1, `fonts/GoudyBookletter1911-OFL.txt` | yes, as pixels in the movie | opening movie (`tools/movie.py`) | rendered to pixels |
| `fonts/KaushanScript.ttf` | Kaushan Script, Google Fonts (Impallari Type) | SIL OFL 1.1, `fonts/KaushanScript-OFL.txt` | yes, as pixels in the graphics | title cards, tournament (`tools/gfx_labels.py`) | rendered to pixels |
