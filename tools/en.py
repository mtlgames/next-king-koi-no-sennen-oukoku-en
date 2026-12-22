"""English text: encoder, proportional font and widths for asm/vwf.asm (width mode 3).

    python -X utf8 tools/en.py                 # self-test
    python -X utf8 tools/en.py dict            # rebuild script/dict.txt from the current English

English strings use the control tokens of tools/codec.py ({nl}, {wait}, {page}, {prince}, {int:00}, ...) and plain
ASCII. The width/kana modes ({half}, {full}, {hira}, {kata}, {hsp}, {ellip}) are Japanese only."""
import collections
import json
import re
import struct
import sys
from functools import lru_cache
from pathlib import Path

from codec import SPECIAL_ENC, TOKEN_RE, default_codec

ROOT = Path(__file__).resolve().parents[1]
BDF = ROOT / "fonts/helvR12.bdf"
DICT = ROOT / "script/dict.txt"

# must match asm/vwf.asm
F_WIDTH, F_GLYPH, F_DICT = 0xC00, 0xC64, 0x157C
FIRST, GLYPHS, DICT_FIRST, DICT_SHORT, DICT_MAX, DICT_SLOTS = 0x20, 97, 0x84, 124, 124 + 3 * 63, 124 + 3 * 64
DICT_WORDS = 200  # the other slots take whole strings (spill)
VWF = 0x17
TIGHT = {"SLPS": 30, "GAME": 15, "TITLE": 5}  # weights for the dictionary: these files can't grow, the others can
JP_ONLY = {"half", "full", "hira", "kata", "suppress", *SPECIAL_ENC}

# codes after ASCII; drawn here, not in the BDF
EXTRA = {
    "…": (0x7F, 9, ["", "", "", "", "", "", "", "#..#..#"]),
    "♥": (0x80, 10, ["", ".##.##", "#######", "#######", "#######", ".#####", "..###", "...#"]),
}
CODE = {chr(c): c for c in range(0x20, 0x7F)} | {ch: v[0] for ch, v in EXTRA.items()}


@lru_cache(None)
def glyphs():
    """[(advance, 12 rows of 16 bits, leftmost pixel = bit 15)] for codes 0x20..0x80"""
    text = BDF.read_text(encoding="latin-1")
    ascent = 9
    out = {}
    for m in re.finditer(r"ENCODING (\d+)\n.*?DWIDTH (\d+) 0\nBBX (\d+) (\d+) (-?\d+) (-?\d+)\nBITMAP\n(.*?)ENDCHAR",
                         text, re.S):
        code, adv, w, h, x, y = map(int, m.groups()[:6])
        if not 0x20 <= code <= 0x7E:
            continue
        rows = [0] * 12
        top = max(ascent - y - h, 0)  # the backquote is one row too high
        for i, line in enumerate(m[7].split()):
            bits = int(line, 16) << (16 - 4 * len(line))
            if bits:
                rows[top + i] |= bits >> x if x >= 0 else bits << -x
        out[code] = (adv, rows)
    for code, adv, art in EXTRA.values():
        rows = [int(r.ljust(16, ".").replace("#", "1").replace(".", "0"), 2) for r in art]
        out[code] = (adv, rows + [0] * (12 - len(rows)))
    for code, (adv, rows) in out.items():
        ink = max((16 - (r & -r).bit_length() + 1 for r in rows if r), default=0)
        if not ink < adv <= 13 and code != 0x20:  # one more pixel for the shadow
            out[code] = (ink + 1, rows)
        assert out[code][0] <= 13, code
    return [out[c] for c in range(FIRST, FIRST + GLYPHS)]


def width(text):
    """Pixels of one row without control tokens that insert text."""
    g, codec, px = glyphs(), default_codec(), 0
    for ch in TOKEN_RE.sub("", text):
        px += g[CODE[ch] - FIRST][0] if ch in CODE else 12
        if ch not in CODE and ch not in codec.sjis_enc:
            raise ValueError(f"no glyph for {ch!r}")
    return px


_override = None


def set_dict(words):
    """Use these dictionary entries instead of script/dict.txt (marker builds)."""
    global _override
    _override = words
    _dict_re.cache_clear()


def load_dict():
    if _override is not None:
        return _override
    if not DICT.is_file():
        return []
    return [json.loads(line) for line in DICT.read_text(encoding="utf-8").splitlines() if line]


def plain(ch):
    if ch in CODE:
        return bytes([CODE[ch]])
    code = default_codec().sjis_enc.get(ch)
    if code is None or not 0x81 <= code[0] <= 0x83:
        raise ValueError(f"unencodable in English: {ch!r}")
    return code


@lru_cache(None)
def _dict_re():
    words = load_dict()
    assert len(words) <= DICT_MAX
    return {w: dict_code(i) for i, w in enumerate(words)}, max(map(len, words), default=0)


def dict_code(i):
    """One byte for the first 124 entries, then 0x81..0x83 and a byte 0x01..0x3f (never a Shift-JIS pair)."""
    if i < DICT_SHORT:
        return bytes([DICT_FIRST + i])
    lead, n = divmod(i - DICT_SHORT, 63)
    return bytes([0x81 + lead, n + 1])


def encode_run(run, use_dict=True):
    """Shortest encoding of a run without control codes (dynamic programming over dictionary entries)."""
    words, longest = _dict_re() if use_dict else ({}, 0)
    n = len(run)
    best = [(0, b"")] * (n + 1)
    for i in range(n - 1, -1, -1):
        b = plain(run[i])
        best[i] = (len(b) + best[i + 1][0], b + best[i + 1][1])
        for k in range(2, min(longest, n - i) + 1):
            code = words.get(run[i:i + k])
            if code and len(code) + best[i + k][0] < best[i][0]:
                best[i] = (len(code) + best[i + k][0], code + best[i + k][1])
    return best[0][1]


def encode(text, use_dict=True):
    """Bytes without the terminator. Every English string starts with the mode switch."""
    codec, out, i = default_codec(), bytearray([VWF]), 0
    use_dict = use_dict and "%s" not in text  # a dictionary code must not swallow a sprintf conversion
    for m in [*TOKEN_RE.finditer(text), None]:
        out += encode_run(text[i:m.start() if m else len(text)], use_dict)
        if not m:
            return bytes(out)
        i = m.end()
        if m[3] is not None or m[1] in JP_ONLY or m[1] not in codec.ctrl_enc:
            raise ValueError(f"{m[0]} is not allowed in English: {text!r}")
        code, argc = codec.ctrl_enc[m[1]]
        args = bytes.fromhex(m[2] or "")
        if len(args) != argc:
            raise ValueError(f"{m[0]}: expected {argc} argument bytes")
        out += bytes([code]) + args


CARD_TITLES = {"SLPS_001940", "SLPS_0019A8"}  # shown by the console's memory card manager, not by the game
# Plain 1-byte ASCII strings in TITLE.BIN written into prince name / display buffers (no 0x17, no dictionary).
RAW_ASCII_IDS = {
    "TITLE_00112C", "TITLE_001134", "TITLE_00113C", "TITLE_001144",
    "TITLE_00114C", "TITLE_001154", "TITLE_00115C", "TITLE_001164",
    "TITLE_00116C", "TITLE_001174", "TITLE_00117C", "TITLE_001184",
    "TITLE_00118C", "TITLE_001194", "TITLE_00119C", "TITLE_0011A4",
    "TITLE_0011AC", "TITLE_0011B0", "TITLE_0011B4", "TITLE_0011B8",
    "TITLE_0011BC", "TITLE_0011C0", "TITLE_0011C4", "TITLE_0011C8",
    "TITLE_0011CC", "TITLE_0011D0", "TITLE_0011D4", "TITLE_0011D8",
    "TITLE_0011DC", "TITLE_0011E0", "TITLE_0011E4", "TITLE_0011E8",
    "TITLE_001284", "TITLE_001290", "TITLE_001298", "TITLE_0012A4",
    "TITLE_0013C4", "TITLE_0013C8", "TITLE_0013CC", "TITLE_0013D0",
    "TITLE_0013D4", "TITLE_0013D8",
    "TITLE_0013DC", "TITLE_0013E4", "TITLE_0013EC", "TITLE_0013F4",
    "TITLE_0013FC", "TITLE_001404", "TITLE_00140C", "TITLE_001414",
    "TITLE_00141C", "TITLE_001424", "TITLE_00142C", "TITLE_001434",
    "TITLE_00143C", "TITLE_001444", "TITLE_00144C", "TITLE_001454",
    "TITLE_00145C", "TITLE_001464", "TITLE_00146C", "TITLE_001474",
    "TITLE_00147C", "TITLE_001484", "TITLE_00148C", "TITLE_001494",
    "TITLE_00149C", "TITLE_0014A4", "TITLE_0014AC", "TITLE_0014B4",
    "TITLE_0014BC", "TITLE_0014C4", "TITLE_0014CC", "TITLE_0014D4",
    "TITLE_0014DC",
    "TITLE_0014E4", "TITLE_0014EC", "TITLE_0014F4",
    "TITLE_0014FC", "TITLE_001508", "TITLE_001510", "TITLE_00151C",
    "TITLE_001528", "TITLE_001530", "TITLE_001534", "TITLE_00153C",
}
ASM_OWNED_IDS = {"TITLE_001018", "TITLE_001030"}  # rewritten directly by asm/title.asm


def card_title(text):
    """Full-width Shift-JIS, the only letters the card manager draws; %s stays for sprintf."""
    data = b"%s".join("".join(chr(ord(c) + 0xFEE0) if c != " " else "\u3000" for c in part).encode("shift_jis")
                      for part in text.split("%s"))
    assert len(data) <= 64  # the title field of a save's header
    return data


spilled = []  # whole encoded strings that tools/insert.py keeps in the slots after the dictionary


def can_spill():
    return len(load_dict()) + len(spilled) < DICT_MAX


def spill(data):
    """Move an encoded string into the font file; returns the string that draws it."""
    assert data[0] == VWF and len(spilled) < DICT_MAX - len(load_dict())
    spilled.append(data[1:])
    return bytes([VWF]) + dict_code(len(load_dict()) + len(spilled) - 1)


def font_blob(half_font):
    """DATAMAIN.BIN[2] with the English font and dictionary appended."""
    assert len(half_font) == F_WIDTH
    g = glyphs()
    blob = bytearray(half_font)
    blob += bytes(a for a, _ in g).ljust(F_GLYPH - F_WIDTH, b"\0")
    for _, rows in g:
        blob += struct.pack(">12H", *rows)
    assert len(blob) == F_DICT
    offs, strings = [2 * DICT_SLOTS] * DICT_SLOTS, bytearray(b"\0")
    for i, w in enumerate([b"".join(map(plain, w)) for w in load_dict()] + spilled):
        slot = i if i < DICT_SHORT else i + 1 + (i - DICT_SHORT) // 63  # trail byte 0 would end the string
        offs[slot] = 2 * DICT_SLOTS + len(strings)
        strings += w + b"\0"
    blob += struct.pack(f"<{DICT_SLOTS}H", *offs) + strings
    return bytes(blob.ljust((len(blob) + 3) & ~3, b"\0"))


def build_dict(runs):
    """Greedy: repeatedly take the substring that saves most, replacing it by a separator."""
    runs, words = collections.Counter(runs), []
    while len(words) < DICT_WORDS:
        count = collections.Counter()
        for run, n in runs.items():
            for i in range(len(run)):
                for k in range(2, min(14, len(run) - i) + 1):
                    count[run[i:i + k]] += n
        size = 1 if len(words) < DICT_SHORT else 2
        word, save = max(((w, (n - 1) * (len(w) - size) - 2) for w, n in count.items()), key=lambda t: (t[1], t[0]))
        if save < 1:
            break
        words.append(word)
        split = collections.Counter()
        for run, n in runs.items():
            for part in run.split(word):
                if len(part) > 1:
                    split[part] += n
        runs = split
    return words


def runs():
    """The English text between control codes. The files with no room to grow count TIGHT times."""
    for e in script_entries():
        if e["en"] and e["status"] != "data":
            for part in TOKEN_RE.sub("\0", e["en"]).split("\0"):
                if part:
                    yield from [part] * TIGHT.get(e["id"].split("_")[0], 1)


def script_entries():
    for path in sorted((ROOT / "script").glob("*.json")):
        yield from json.loads(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    if sys.argv[1:] == ["dict"]:
        words = build_dict(runs())
        DICT.write_text("".join(json.dumps(w, ensure_ascii=False) + "\n" for w in words), encoding="utf-8",
                        newline="\n")
        print(len(words), "entries")
    else:
        assert encode("Hi{nl}", False) == b"\x17Hi\x0d"
        assert encode("{prince}{macro:00}♥", False) == b"\x17\x15\x1f\x00\x80"
        assert card_title("A %s") == b"\x82\x60\x81\x40%s"
        assert width("il") < width("WM") and len(glyphs()) == GLYPHS
        for bad in ("{half}a", "日", "[7E]", "{int}"):
            try:
                encode(bad)
            except ValueError:
                continue
            raise AssertionError(bad)
        assert build_dict(["the cat", "the dog", "the owl"])[0] == "the "
        print("en selftest ok: average advance %.1f px" % (width("the quick brown fox jumps over the lazy dog") / 43))
