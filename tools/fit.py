"""Which box each string is drawn in, word wrap for the English, and the pixel lint.

    python -X utf8 tools/fit.py            # the width gate: lint every English string, then the skill's boxes.py
    python -X utf8 tools/fit.py ID...      # show the box of a string and its wrapped English

Boxes come from the code (tools/debug/windows.py) and, for tables, from script/boxes_manual.tsv.
Translators never write line breaks in speech: layout() breaks at spaces. The engine itself wraps in mid-word."""
import collections
import json
import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import en  # noqa: E402
import windows  # noqa: E402
from codec import TOKEN_RE  # noqa: E402
from extract import TARGETS  # noqa: E402

Box = collections.namedtuple("Box", "group px rows bytes flags")
# Widest text a token can insert, in pixels: a five-kana prince name is 60 px, the English entry allows no more.
INSERTS = {"prince": 60, "c14": 60, "str": 100}
# {c16:NN} (0x800282c4) by what it inserts: these from a table, the others a prince (60 px) or a girl (62 px)
C16_GROUPS = {"02": "name/place", "06": "game/stat name", "07": "status/rank", "0E": "name/item"}
C16_PRINCE = {"00", "01", "04", "0A", "0D"}
PRINTF_IDS = {"SLPS_001940", "SLPS_00200C", "SLPS_00201C", "SLPS_057584"}  # sprintf formats
# What {str} holds where 100 px is too pessimistic: a colour code, a match number, a name, a training course
STR_PX = {"GAME_000D78": 0, "YAROH_000D4C": 8, "YAROH_000DA8": 62, "YAROH_000DE4": 62, "GSUB_001EC0": 62,
          "GSUB_00070C": 62, "GSUB_000A34": 62, "GMAIN_000378": 108,
          "GMAIN_035504": 0}
MACRO = {"00": "王子様", "01": "王子", "02": "冒険"}
SPEECH = re.compile(r"dialogue|title/speech|battle/(shout|message)|yaroh/announcer|win\d+x\d+")


@lru_cache(None)
def entries():
    return {e["id"]: e for stem, *_ in TARGETS
            for e in json.loads((ROOT / f"script/{stem}.json").read_text(encoding="utf-8")) if e["status"] != "data"}


@lru_cache(None)
def rules():
    out = []
    for line in (ROOT / "script/boxes_manual.tsv").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        where, group, px, rows, size, flags = line.split("\t")
        m = re.fullmatch(r"([A-Z0-9]+)([_@])(\w+)-(\w+)(?:%(\d+)\+(\d+))?", where)
        out.append((m[1], m[2], int(m[3], 16), int(m[4], 16), int(m[5] or 0), int(m[6] or 0),
                    Box(group, int(px), int(rows), int(size), flags)))
    return out


def manual(e):
    stem, off = e["id"].rsplit("_", 1)
    words = [int(r["addr"], 16) for r in e["refs"] if r["type"] == "word"]
    found = []
    for name, kind, lo, hi, stride, field, box in rules():
        if name != stem:
            continue
        hits = [int(off, 16)] if kind == "_" and not found else words if kind == "@" else []
        if any(lo <= a <= hi and (not stride or (a - lo) % stride == field) for a in hits):
            if box not in found:
                found.append(box)
            if kind == "_":
                break
    return found


def token_px(m):
    name, arg = m[1], m[2] or ""
    if name == "macro":
        return 56  # "adventure"; "Prince" is 37
    if name in ("int", "idxint"):
        return 8 * max(int(arg, 16) & 15, 1)
    if name == "c16":
        return 60 if arg in C16_PRINCE else widest(C16_GROUPS[arg]) if arg in C16_GROUPS else 62
    return INSERTS.get(name, 0)


@lru_cache(None)
def widest(group):
    """Pixels of the widest name of a table, in English once translated."""
    names = [e["en"] or "" for sid, e in entries().items() if any(b.group == group for b in boxes()[sid])]
    return max(en.width(n) for n in names) if all(names) else 96


def speech(found, text):
    """Free-flowing text that layout() wraps."""
    return bool(found) and all(SPEECH.fullmatch(b.group) and b.rows > 1 for b in found) and "{choice}" not in text


def line_px(line):
    """Where the row ends: {cx:NN} moves the pen to 8 * NN, the rest advances it."""
    end = pen = at = 0
    for m in TOKEN_RE.finditer(line):
        pen += en.width(line[at:m.start()])
        end = max(end, pen)
        pen = 8 * int(m[2], 16) if m[1] == "cx" else pen + token_px(m)
        at = m.end()
    return max(end, pen + en.width(line[at:]))


def jp_px(line):
    """A Japanese line; {half} runs are 8 px a character, the rest 12."""
    px, size, pos = 0, 12, 0
    line = re.sub(r"\[[0-9A-F]{2}\]\[[0-9A-F]{2}\]", "あ", line)
    for m in [*TOKEN_RE.finditer(line), None]:
        px += size * (m.start() if m else len(line)) - size * pos
        if m is None:
            return px
        pos = m.end()
        size = 8 if m[1] == "half" else 12 if m[1] == "full" else size
        px += 8 if m[1] == "hsp" else 12 if m[1] == "ellip" or m[3] is not None else \
            62 if m[1] == "c16" else 12 * len(MACRO[m[2]]) if m[1] == "macro" else token_px(m)


def split_lines(text):
    """[[line, ...] per page]"""
    return [page.split("{nl}") for page in text.split("{page}")]


@lru_cache(None)
def boxes():
    """{id: [Box, ...]}"""
    out, columns = {}, collections.defaultdict(int)
    seen = {}
    for stem, *_ in TARGETS:
        for sid, sizes in windows.drawn(stem).items():
            seen.setdefault(sid, set()).update(s for s in sizes if s)
    for sid, e in entries().items():
        stem, off = sid.rsplit("_", 1)
        ruled = any(r[:4] == (stem, "_", int(off, 16), int(off, 16)) for r in rules())  # a rule for this one string
        if ruled:
            seen.pop(sid, None)
        out[sid] = manual(e) if not seen.get(sid) or any(r["type"] == "word" for r in e["refs"]) else []
        for w, h in sorted(seen.get(sid, ())):
            out[sid].append(Box("dialogue" if (w, h) == (240, 48) else f"win{w}x{h}", w, max(h // 16, 1), 0, ""))
        for b in out[sid]:
            widest = max(jp_px(x) for page in split_lines(e["jp"]) for x in page)
            columns[b.group] = max(columns[b.group], widest)
    for sid, found in out.items():
        rows = max(len(p) for p in split_lines(entries()[sid]["jp"]))
        out[sid] = [b._replace(px=b.px or columns[b.group], rows=b.rows or rows) for b in found]
    return out


def wrap(line, px):
    if line_px(line) <= px:
        return [line]  # with its leading spaces: some memos are drawn with them
    out = [""]
    for word in line.split(" "):
        trial = f"{out[-1]} {word}" if out[-1] else word
        if line_px(trial) <= px or not TOKEN_RE.sub("", out[-1]).strip() and not line_px(out[-1]):
            out[-1] = trial
        else:
            out.append(word)
    return out


def layout(sid, text):
    """The text as inserted: speech wrapped at spaces, centred lines given their {cx}."""
    found = boxes().get(sid) or []
    if not found:
        return text
    px = min(b.px for b in found)
    if speech(found, text):
        spare = INSERTS["str"] - STR_PX.get(sid, INSERTS["str"])
        text = "{page}".join("{nl}".join("{nl}".join(wrap(x, px + spare * x.count("{str}"))) for x in p)
                             for p in split_lines(text))
    if any(b.flags == "centre" for b in found):
        text = re.sub(r"\{cx:..\}", "", text).strip()
        text = "{cx:%02X}" % max((px - line_px(text)) // 8, 0) + text
    return text


def problems(sid, text):
    """Lint of one laid-out string."""
    out = []
    spare = INSERTS["str"] - STR_PX.get(sid, INSERTS["str"])
    for b in boxes().get(sid, ()):
        for page in split_lines(text):
            if len(page) > b.rows:
                out.append(f"{sid}: {len(page)} rows, {b.group} has {b.rows}")
            for x in page:
                px = line_px(x) - spare * x.count("{str}")
                if px > b.px and b.group not in ("debug", "title/menu"):
                    out.append(f"{sid}: {px} px, {b.group} has {b.px}: {TOKEN_RE.sub('', x)}")
        if b.bytes and len(en.encode(text)) > b.bytes:
            out.append(f"{sid}: {len(en.encode(text))} bytes, {b.group} holds {b.bytes}")
    return out


def main(ids):
    bad = []
    for sid, e in entries().items():
        if ids and sid not in ids:
            continue
        text = layout(sid, e["en"]) if e["en"] else ""
        if ids:
            print(sid, *boxes()[sid], text)
        bad += problems(sid, text) if text else []
        if not boxes()[sid]:
            bad.append(f"{sid}: no box: {e['jp'][:50]}")
    if not ids:
        with open(ROOT / "work/boxes_text.tsv", "w", encoding="utf-8", newline="\n") as f:
            for sid, found in boxes().items():
                e = entries()[sid]
                for b in found:
                    row = [TOKEN_RE.sub("", (e[k] or "").replace("{nl}", "\\n").replace("{page}", "\\n"))
                           for k in ("jp", "en")]
                    f.write("\t".join([sid, b.group, *row]) + "\n")
    print("\n".join(bad[:60]))
    print(f"fit: {len(bad)} problems, {len(set(b.group for v in boxes().values() for b in v))} box groups")
    gate = 0 if ids else subprocess.run([sys.executable, "-X", "utf8", "tools/sk.py", "boxes.py", "work/boxes_text.tsv",
                                         "docs/boxes.tsv", "--root", "."], cwd=ROOT).returncode
    return 1 if bad or gate else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
