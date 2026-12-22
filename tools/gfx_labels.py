"""Draw the English graphics text into gfx/out/ from the original images (needs work/tree, see tools/build.py).

    python -X utf8 tools/gfx_labels.py

Each function is one row of docs/re/graphics.md. tools/gfx.py puts the PNGs back on the disc."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import en
import gfx

FONTS = gfx.ROOT / "fonts"
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
# 7 px capitals for the stat plates and day cells, where Helvetica 12 is too wide
SMALL = {
    "A": " ## |#  #|#  #|####|#  #|#  #|#  #", "B": "### |#  #|#  #|### |#  #|#  #|### ",
    "D": "### |#  #|#  #|#  #|#  #|#  #|### ", "Y": "#   #|#   #| # # |  #  |  #  |  #  |  #  ",
    "C": " ## |#  #|#   |#   |#   |#  #| ## ", "E": "####|#   |#   |### |#   |#   |####", "F": "####|#   |#   |### |#   |#   |#   ",
    "G": " ## |#  #|#   |# ##|#  #|#  #| ###", "J": "  #|  #|  #|  #|  #|# #|## ",
    "K": "#  #|#  #|# # |##  |# # |#  #|#  #", "L": "#   |#   |#   |#   |#   |#   |####",
    "M": "#   #|## ##|# # #|# # #|#   #|#   #|#   #", "P": "### |#  #|#  #|### |#   |#   |#   ",
    "S": " ###|#   |#   | ## |   #|   #|### ", "T": "#####|  #  |  #  |  #  |  #  |  #  |  #  ",
    "W": "#   #|#   #|#   #|# # #|# # #|## ##|#   #",
    "a": "||" "### |   #| ###|#  #| ###", "b": "#   |#   |### |#  #|#  #|#  #|### ",
    "c": "|| ##|#  |#  |#  | ##", "d": "   #|   #| ###|#  #|#  #|#  #| ###",
    "e": "|| ## |#  #|####|#   | ###", "g": "|| ###|#  #|#  #|#  #| ###|   #| ## ",
    "h": "#   |#   |### |#  #|#  #|#  #|#  #", "i": "#||#|#|#|#|#", "k": "#   |#   |#  #|# # |##  |# # |#  #", "l": "#|#|#|#|#|#|#",
    "n": "||### |#  #|#  #|#  #|#  #", "o": "|| ## |#  #|#  #|#  #| ## ",
    "p": "||### |#  #|#  #|#  #|### |#   |#   ", "r": "||# #|## |#  |#  |#  ",
    "s": "|| ##|#  | # |  #|## ", "t": " # | # |###| # | # | # | ##",
    "u": "||#  #|#  #|#  #|#  #| ###", "w": "||#   #|#   #|# # #|# # #| # # ",
    "y": "||#  #|#  #|#  #|#  #| ###|   #| ## ",
}


def small(text):
    """-> bool array, 9 rows"""
    cols = []
    for ch in text:
        rows = (SMALL[ch].split("|") + [""] * 9)[:9]
        w = max(map(len, rows))
        cols += [np.array([[c == "#" for c in r.ljust(w)] for r in rows]), np.zeros((9, 1), bool)]
    return np.hstack(cols[:-1])


def helv(text):
    """The dialogue font -> bool array, 12 rows"""
    g = en.glyphs()
    return np.hstack([[[bool(row >> 15 - x & 1) for x in range(adv)] for row in rows]
                      for adv, rows in (g[ord(c) - en.FIRST] for c in text)])


def ttf(text, name, size, weight=None, shear=0.0, stretch=1.0):
    """-> bool array cropped to the ink"""
    font = ImageFont.truetype(str(FONTS / f"{name}.ttf"), size * 4)
    if weight:
        font.set_variation_by_axes([weight])
    im = Image.new("L", (int(font.getlength(text)) + size * 8, size * 12))
    ImageDraw.Draw(im).text((size * 2, size * 2), text, font=font, fill=255)
    if shear:
        im = im.transform(im.size, Image.AFFINE, (1, shear, -shear * size * 4, 0, 1, 0), Image.BICUBIC)
    im = im.crop(im.getbbox())
    im = im.resize((max(1, round(im.width * stretch / 4)), round(im.height / 4)), Image.BOX)
    return np.asarray(im) >= 110


def grow(mask, reach=1):
    m = np.pad(mask, reach)
    out = m.copy()
    for dy in range(-reach, reach + 1):
        for dx in range(-reach, reach + 1):
            out |= np.roll(m, (dy, dx), (0, 1))
    return out


def put(a, mask, x, y, colour):
    h, w = mask.shape
    assert x >= 0 and y >= 0 and y + h <= a.shape[0] and x + w <= a.shape[1], (x, y, w, h, a.shape)
    a[y:y + h, x:x + w][mask] = colour


def load(rel, *chunks):
    """Images side by side as one array"""
    ims = [np.asarray(gfx.dump(rel, i)) for i in chunks]
    h = max(i.shape[0] for i in ims)
    return np.hstack([np.pad(i, ((0, h - i.shape[0]), (0, 0), (0, 0))) for i in ims]).copy()


def save(a, rel, *chunks):
    gfx.OUT.mkdir(parents=True, exist_ok=True)
    x = 0
    for i in chunks:
        w, h = gfx.dump(rel, i).size
        folder, name = rel[:-4].split("/")
        Image.fromarray(a[:h, x:x + w]).save(gfx.OUT / f"{'' if folder == 'DATA' else folder + '+'}{name}_{i}.png")
        x += w


def title_menu():
    rel = "DATA/DATATTL.BIN"
    a = load(rel, 6) * 0
    for i, text in enumerate(("Scenario Mode", "Versus Mode", "Continue", "Before You Play")):
        m = ttf(text, "Baloo2", 15, 800)
        m = ttf(text, "Baloo2", 15, 800, stretch=min(1, 84 / m.shape[1]))
        assert m.shape[0] <= 14, text
        for k, fill in enumerate(((246, 213, 213, 255), (213, 41, 32, 255))):
            y = i * 32 + k * 16 + 1
            put(a, grow(m), 2, y - 1, (255, 106, 115, 255))
            put(a, m, 3, y, fill)
    save(a, rel, 6)


def master_card():
    rel = "DATA/DATATTL.BIN"
    a = load(rel, 16)
    ink = (a[..., :3].max(2) < 12) & (a[..., 3] > 0)
    for x0, y0, x1, y1 in ((136, 20, 236, 62), (136, 54, 236, 92), (112, 90, 172, 134)):
        a[y0:y1, x0:x1][ink[y0:y1, x0:x1]] = 0
    for text, x, y in (("Until", 146, 26), ("master:", 136, 62)):
        put(a, ttf(text, "KaushanScript", 31), x, y, (0, 0, 0, 255))
    # the palette's opaque black, not the transparent entry
    black = np.asarray(gfx.dump(rel, 16))[ink][0]
    a[(a == (0, 0, 0, 255)).all(2)] = black
    save(a, rel, 16)


def name_plate():
    """Widen the dialogue frame's gold name-plate box from 80 px (x=64..143) to 144 px (x=0..143),
    matching wider.py (x=0xA1, w=0x8E) so all 43 English speaker names fit cleanly inside the frame."""
    rel = "DATA/DATAMAIN.BIN"
    a = load(rel, 13)
    gold = a[80, 100].copy()
    black = a[85, 100].copy()
    a[80, 0:144] = gold
    a[81:95, 0] = gold
    a[81:95, 1:143] = black
    a[81:95, 143] = gold
    a[95, 0:144] = gold
    save(a, rel, 13)


def loading():
    rel = "DATA/DATAMAIN.BIN"
    a = load(rel, 9, 11)
    heart = 283
    a[:, :heart] = 0
    ys = np.nonzero(np.asarray(load(rel, 9, 11))[..., 3].any(1))[0]
    m = ttf("Just a moment", "PatrickHand", 34, shear=0.2, stretch=1.2)
    assert m.shape[1] < 268, m.shape
    put(a, m, heart - m.shape[1] - 12, ys[0], (49, 49, 246, 255))
    save(a, rel, 9, 11)


def hud():
    """The board's date panel: `5 / 10 (Mo)   Days left 12`, and the day cells it takes the weekday from"""
    rel = "DATA/DATACAL.BIN"
    a = load(rel, 0)
    colours, n = np.unique(a[58:69, 125:187].reshape(-1, 4), axis=0, return_counts=True)
    paper = colours[n.argmax()]
    inks = [c for c in colours if c[3] and c[2] > c[0] + 60]
    blue = min(inks, key=lambda c: int(c[0]))
    for x0, y0, x1, y1 in ((38, 18, 40, 29), (0, 57, 11, 69), (33, 57, 47, 70), (124, 57, 188, 70), (219, 57, 234, 70)):
        a[y0:y1, x0:x1] = paper
    slash = np.array([[x == 5 - y // 2 for x in range(6)] for y in range(11)])
    put(a, slash, 2, 57, blue)
    put(a, helv("Days left"), 126, 55, blue)
    old = a[24:39, 48:160].copy()
    a[24:39, 48:160] = 0
    for i, day in enumerate(DAYS):
        cell = old[:, i * 16:i * 16 + 16]
        ink = cell[cell[..., 3] > 0]
        m = small(day[:2])
        put(a, m, 48 + i * 16 + (13 - m.shape[1]) // 2, 27, ink[ink[:, :3].sum(1).argmin()] if i < 5 else ink[
            np.ptp(ink[:, :3].astype(int), axis=1).argmax()])
    save(a, rel, 0)


def day_strip():
    rel = "DATA/DATA.BIN"
    a = load(rel, 0)
    for i, day in enumerate(DAYS):
        cell = a[88:104, i * 16:i * 16 + 16]
        flat = cell.reshape(-1, 4)
        colours, n = np.unique(flat, axis=0, return_counts=True)
        ink, paper = sorted(colours[n.argsort()[::-1][:2]], key=lambda c: int(c[:3].sum()))
        cell[:15] = paper
        m = small(day)
        put(a, m, i * 16 + (16 - m.shape[1]) // 2, 92, ink)
    save(a, rel, 0)


def small_font():
    """年月火水木金土日 in the 8x8 font sheet, one letter each"""
    for rel in ("DATA/DATAIT.BIN", "BATTLE/DATAIT.BIN"):
        a = load(rel, 1)
        a[224:232, 64:128] = 0
        for i, letter in enumerate("YMTWTFSD"):
            put(a, small(letter)[:7], 64 + i * 8 + 1, 224, (255, 255, 255, 255))
        save(a, rel, 1)


def month_sheets():
    rel = "DATA/DATACAL.BIN"
    for n in range(4, 52, 4):
        a = load(rel, n, n + 2)
        for i, day in enumerate(DAYS):
            x0, x1 = i * 40 + 6, i * 40 + 36
            cell = a[1:14, x0:x1]
            v = cell[..., :3].astype(int)
            paper = np.median(v.reshape(-1, 3), axis=0)
            low = v.min(2) < paper.min() - 22
            ink = tuple(cell[low][np.argmin(v[low].min(1))])
            keep = ~low
            for y in range(cell.shape[0]):
                good = np.nonzero(keep[y])[0]
                for x in np.nonzero(low[y])[0]:
                    cell[y, x] = cell[y, good[abs(good - x).argmin()]]
            m = helv(day)
            m = m[m.any(1).argmax():][:12]
            put(a, m, i * 40 + (40 - m.shape[1]) // 2 + 1, 2, ink)
        save(a, rel, n, n + 2)


def stat_plates():
    rel = "DATA/DATAPRIN.BIN"
    a = load(rel, 20, 22)
    names = ("Knowledge Grace Courage Sociability", "Justice Leadership Luck Enterprise",
             "Artistry Morality Patience Curiosity")
    for row, line in enumerate(names):
        for x, name in zip((8, 61, 211, 264), line.split()):
            y = 75 + 67 * row
            a[y:y + 14, x + 2:x + 46] = (57, 65, 189, 255)
            m = small(name)
            put(a, m, x + (48 - m.shape[1]) // 2, y + 3, (255, 255, 255, 255))
    save(a, rel, 20, 22)


def tournament():
    rel = "DATA/YAROTTL.BIN"
    for i, text in enumerate(("Autumn", "Winter", "Spring", "Summer")):
        a = load(rel, i)
        solid = a[a[..., 3] > 0]
        colours, n = np.unique(solid, axis=0, return_counts=True)
        a[:] = 0
        m = ttf(text, "KaushanScript", 86)
        m = ttf(text, "KaushanScript", 86, stretch=min(1, (a.shape[1] - 6) / m.shape[1]))
        put(a, m, (a.shape[1] - m.shape[1]) // 2, (a.shape[0] - m.shape[0]) // 2, colours[n.argmax()])
        save(a, rel, i)
    a = load(rel, 5)
    ys, xs = np.nonzero(a[..., 3])
    a[:] = 0
    m = ttf("Tournament", "KaushanScript", 66)
    m = ttf("Tournament", "KaushanScript", 66, stretch=min(1, 300 / m.shape[1]))
    x, y = (xs.min() + xs.max() - m.shape[1]) // 2, ys.max() - m.shape[0] - 2
    put(a, m, x + 3, y + 3, (49, 49, 49, 255))
    put(a, m, x, y, (255, 255, 255, 255))
    save(a, rel, 5)


if __name__ == "__main__":
    for draw in (title_menu, master_card, loading, name_plate, hud, day_strip, small_font, month_sheets, stat_plates, tournament):
        draw()
        print(draw.__name__)
