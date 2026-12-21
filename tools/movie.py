"""English text in the opening movie STR/OP.STR: the prologue, the voice credits on the name cards, the profile taglines.

    python -X utf8 tools/movie.py          # edit the frames, rebuild work/movie/OP.STR (Java + jPSXdec, about 1 min)

Only the macroblocks around the text are encoded again (jPSXdec partial-replace), so the patch stays small.
tools/build.py takes the result through files(); it is rebuilt when this file or the font changes."""
import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
JAR = ROOT / "tools/jpsxdec/jpsxdec_v2.1-beta/jpsxdec.jar"
FONT = ROOT / "fonts/GoudyBookletter1911.ttf"
SRC = ROOT / "work/tree/STR/OP.STR"
OUT = ROOT / "work/movie"

# frame numbers are jPSXdec's, from 0
PROLOGUE = (20, 230)
PROLOGUE_LINES = [  # (top of the Japanese line, English); each line fades in with the Japanese one
    (47, "\u201cThe lad the ladies love shall be next king!\u201d"),
    (65, "It all began with these words from the King."),
    (84, "Twelve girls hold your fate in their hands."),
    (103, "Win their hearts,"),
    (121, "and make the throne your own!"),
    (140, "So go on, fight for love with all you've got!"),
]
NAME_CARDS = {  # first frame of 30: (text on the right half?, voice; spelled as in the staff roll, script/final.json)
    379: (1, "Hiroko Kasahara"), 437: (0, "Yuri Amano"), 525: (1, "Minami Takayama"), 568: (0, "Keiko Han"),
    627: (1, "Hiromi Tsuru"), 686: (0, "Yuko Minaguchi"), 745: (1, "Kae Araki"), 813: (0, "Yumi Toma"),
    885: (1, "Kikuko Inoue"), 952: (0, "Masako Katsuki"), 982: (1, "Emi Shinohara"), 1043: (0, "Sakura Tange"),
}
PROFILES = [(467, 480), (555, 567), (843, 858), (915, 920), (1119, 1585), (1615, 1626)]
TAGLINES = {  # a frame that shows the card: the nickname as in script/game.json
    1129: "Miss Selfish", 1179: "Treasure Collector", 1229: "Cowardly Kunoichi", 1259: "Masked Beauty",
    1299: "Cute Little Miser", 1349: "Dancing Loudspeaker", 1389: "Red-Hot Cannonball", 1419: "Dill the People-Hater",
    1454: "Human Experiment Terror", 1489: "Pilot on the Sea of Love", 1539: "Slapstick Sister",
    1619: "Silent Songstress",
}


def jpsxdec(*args):
    r = subprocess.run(["java", "-jar", str(JAR), *map(str, args)], cwd=OUT, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"jpsxdec {args}: {r.stdout[-1500:]} {r.stderr[-1500:]}")


def text_mask(text, size, x, y, bold=0.0, shear=0.0, centre=False):
    """Alpha (208x320, 0..1) of text whose baseline is y, drawn at 4x."""
    im = Image.new("L", (1280, 832))
    font = ImageFont.truetype(str(FONT), size * 4)
    d = ImageDraw.Draw(im)
    if centre:
        x -= d.textlength(text, font) / 8
    d.text((x * 4, y * 4), text, 255, font, anchor="ls", stroke_width=round(bold * 4))
    if shear:
        im = im.transform(im.size, Image.AFFINE, (1, shear, -shear * y * 4, 0, 1, 0), Image.BILINEAR)
    return np.asarray(im.resize((320, 208), Image.LANCZOS)).astype(float) / 255


def paint(a, mask, colour):
    return a + (np.array(colour, float) - a) * mask[..., None]


def shadowed(a, mask, colour, alpha=1.0, shadow=(0, 0, 0)):
    for dx, dy in (1, 1), (2, 1), (1, 2):
        a = paint(a, np.roll(mask, (dy, dx), (0, 1)) * alpha * 0.8, shadow)
    return paint(a, mask * alpha, colour)


def prologue(frame):
    """{frame: picture}"""
    a, b = PROLOGUE
    bg, last = frame(a + 2), frame(b - 10)
    masks = [text_mask(t, 15, 20, y + 13, 0.35, 0.2) for y, t in PROLOGUE_LINES]
    out = {}
    for f in range(a + 3, b + 1):
        src = frame(f)
        if np.abs(src[180:] - bg[180:]).mean() > 12:  # the picture after the prologue
            break
        img = bg.copy()
        for (y, _), m in zip(PROLOGUE_LINES, masks):
            full, now = (np.abs(p[y:y + 17, 20:300] - bg[y:y + 17, 20:300]).mean() for p in (last, src))
            img = shadowed(img, m, (255, 255, 255), float(np.clip((now - 2) / (full - 2), 0, 1)))
        out[f] = img, (16, 32, 288, 144)
    return out


def name_cards(frame):
    out = {}
    for first, (right, voice) in NAME_CARDS.items():
        x0, x1 = (144, 304) if right else (16, 176)
        text = text_mask(f"(Voice: {voice})", 13, 218 if right else 92, 175, 0.2, centre=True)
        for f in range(first, first + 30):
            img = frame(f)
            part = img[160:180, x0:x1]
            gold = part[..., 0] - part[..., 2] > 22  # everything else on the card's text side is grey
            gold[:3] = False  # the tails of the name's letters
            oval = np.zeros_like(gold)
            oval[:, :6 if right else 0] = True
            if not right:
                oval[:, -12:] = True
            mask = cv2.dilate((gold & ~oval).astype(np.uint8), np.ones((3, 3), np.uint8))
            mask[:3] = 0
            clean = cv2.inpaint(part.clip(0, 255).astype(np.uint8), mask, 3, cv2.INPAINT_TELEA)
            img = img.copy()
            img[160:180, x0:x1] = clean
            out[f] = shadowed(img, text, (236, 190, 40), shadow=(40, 30, 0)), (x0, 160, x1 - x0, 32)
    return out


def profiles(frame):
    def line(f):
        return frame(f)[131:146, 64:270]
    refs = {f: line(f) for f in TAGLINES}
    out = {}
    for a, b in PROFILES:
        for f in range(a, b + 1):
            best, diff = min(((r, np.abs(line(f) - p).mean()) for r, p in refs.items()), key=lambda t: t[1])
            assert diff < 6, (f, best, diff)
            img = frame(f).copy()
            left = 64 + int(np.where(refs[best].max(axis=(0, 2)) > 90)[0].min())
            img[131:147, 64:270] = 0
            img = paint(img, text_mask(TAGLINES[best], 13, left, 142, 0.1), (235, 235, 235))
            out[f] = img, (64, 128, 208, 32)
    return out


def build():
    for d in "orig", "new":
        shutil.rmtree(OUT / d, ignore_errors=True)
        (OUT / d).mkdir(parents=True)
    jpsxdec("-f", SRC, "-x", "src.idx")
    spans = [PROLOGUE, (379, 720), (745, 1073), (1119, 1627)]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda s: jpsxdec("-x", "src.idx", "-i", 0, "-vf", "png", "-start", s[0], "-end", s[1], "-noaud",
                                        "-dir", OUT / "orig"), spans))
    files = {int(p.stem.split("[")[-1].rstrip("]")): p for p in (OUT / "orig").rglob("*.png")}

    def frame(f):
        return np.asarray(Image.open(files[f]).convert("RGB")).astype(float)

    done = prologue(frame) | name_cards(frame) | profiles(frame)
    xml = ['<?xml version="1.0"?>', '<str-replace version="0.3">']
    for f, (img, rect) in sorted(done.items()):
        Image.fromarray(img.round().clip(0, 255).astype(np.uint8)).save(OUT / f"new/{f:04d}.png")
        xml.append(f'  <partial-replace frame="{f}" tolerance="0" rect="{",".join(map(str, rect))}">new/{f:04d}.png'
                   "</partial-replace>")
    (OUT / "replace.xml").write_text("\n".join([*xml, "</str-replace>"]) + "\n", encoding="utf-8")
    part = OUT / "part.STR"
    shutil.copyfile(SRC, part)
    jpsxdec("-f", part, "-x", "part.idx")
    jpsxdec("-x", "part.idx", "-i", 0, "-replaceframes", "replace.xml")
    assert part.stat().st_size == SRC.stat().st_size
    part.replace(OUT / "OP.STR")
    (OUT / "OP.key").write_text(key())
    return len(done)


def key():
    return hashlib.sha1(Path(__file__).read_bytes() + FONT.read_bytes()).hexdigest()


def files():
    """{tree path: bytes} for the build."""
    if not (OUT / "OP.key").is_file() or (OUT / "OP.key").read_text() != key():
        build()
    return {"STR/OP.STR": (OUT / "OP.STR").read_bytes()}


if __name__ == "__main__":
    print(build(), "frames replaced")
    new, old = (OUT / "OP.STR").read_bytes(), SRC.read_bytes()
    sectors = sum(new[i:i + 2336] != old[i:i + 2336] for i in range(0, len(old), 2336))
    print(f"{sectors} of {len(old) // 2336} sectors changed, {sectors * 2336 / 1e6:.1f} MB")
    sys.exit(0)
