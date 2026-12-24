"""Put English strings into SLPS_008.58 and MOD/*.BIN, and the English font into DATAMAIN.BIN.

Every translated string is relocated: into the space of the Japanese strings it replaces, then past the end of the
overlay. All pointers and lui/addiu pairs are rewritten, also those in other binaries. Strings nobody points at and
fixed-width name fields are written in place.

build_files(texts) returns {tree path: bytes} and a log of every write; tools/build.py stages them."""
import collections
import json
import re
import struct
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import en
import fit
import gfx
from codec import TOKEN_RE
from extract import NON_TEXT_RANGES, OP_NAMES, TARGETS, TREE, non_code_ranges, scan_refs
from wider import WIDER

ROOT = Path(__file__).resolve().parents[1]
ARMIPS = ROOT / "tools/armips/armips.exe"
EXE = "SLPS_008.58"
TITLE = "MOD/TITLE.BIN"
FONT = "DATA/DATAMAIN.BIN"

# First RAM address an overlay must not reach (docs/re/disc.md section 4). GMAIN shares no time with slot 3, and
# above slot 3 only the heap follows. HEAP_BASE is where asm/vwf.asm moves the heap (originally 0x80102000).
SLOT2, SLOT3, HEAP, HEAP_BASE = 0x800CA000, 0x800E7000, 0x80120000, 0x80105000
LIMIT = {"slps": None, "game": SLOT2, "title": SLOT2, "gopen": 0x800BD000, "gmain": HEAP_BASE}
BSS_MARGIN = 0x80  # past the last variable the code addresses behind the file


class Misfit(ValueError):
    pass


@lru_cache(None)
def original(rel):
    return (TREE / rel).read_bytes()


@lru_cache(None)
def entries(stem):
    return json.loads((ROOT / f"script/{stem}.json").read_text(encoding="utf-8"))


def limit(stem, base):
    return LIMIT[stem] if stem in LIMIT else SLOT3 if base == SLOT2 else HEAP


def built_addresses(buf, code):
    """Every address made by lui + a low half in the code ranges."""
    for lo, hi in code:
        lui = {}
        for o in range(lo, min(hi, len(buf) - 3), 4):
            w = struct.unpack_from("<I", buf, o)[0]
            op, rs, rt, imm = w >> 26, w >> 21 & 31, w >> 16 & 31, w & 0xFFFF
            if op == 0x0F:
                lui[rt] = imm << 16
            elif op in OP_NAMES and rs in lui:
                yield lui[rs] + (imm if op == 0x0D else imm - 0x10000 if imm & 0x8000 else imm)
                if op < 0x28 and rt == rs:
                    lui.pop(rt)


@lru_cache(None)
def append_start(stem):
    _, rel, base, _, code = next(t for t in TARGETS if t[0] == stem)
    buf = original(rel)
    end = base + len(buf)
    last = max((a for a in built_addresses(buf, code) if end <= a < end + 0x400), default=None)
    return end if last is None else (last + BSS_MARGIN + 3) & ~3


@lru_cache(None)
def foreign_refs(stem):
    """{string offset: [(other file, ref)]}: references from the other binaries to this one's strings."""
    _, rel, base, data, _ = next(t for t in TARGETS if t[0] == stem)
    out = collections.defaultdict(list)
    if base >= SLOT2:
        return out  # only the resident EXE and slot 1 are visible to other overlays
    starts = {int(e["offset"], 16) for e in entries(stem) if e["status"] != "data"}
    for other, orel, obase, _, ocode in TARGETS:
        if other == stem or other == "slps" or (obase < SLOT2 and base != 0x8000F800):
            continue
        obuf = original(orel)
        refs = scan_refs(obuf, base, data, ocode, word_ref_ranges=non_code_ranges(len(obuf), ocode))
        for off, rs in refs.items():
            if off in starts:
                out[off] += [(orel, r) for r in rs]
    return out


def pack(strings, pieces, tail, top):
    """Best fit into the free pieces, then from tail on. Returns ({string: offset}, end, bytes too many)."""
    pieces, places, over = [list(p) for p in pieces], {}, 0
    for data in sorted(strings, key=lambda d: (-len(d), d)):
        fit = min((p for p in pieces if p[1] - p[0] >= len(data)), key=lambda p: p[1] - p[0], default=None)
        if fit:
            places[data] = fit[0]
            fit[0] += len(data)
        elif tail is not None:
            places[data] = tail
            tail += len(data)
        else:
            over += len(data)
    return places, tail, over if tail is None else tail - top


def insert_file(stem, texts, patches, log, locs=None):
    """Write the strings of one binary into patches[rel]; texts = {id: English}."""
    _, rel, base, _, _ = next(t for t in TARGETS if t[0] == stem)
    orig, buf = original(rel), patches[rel]

    def put(path, off, data, by):
        src = original(path)
        log.append((path, off, src[off:off + len(data)], bytes(data), by))
        patches[path][off:off + len(data)] = data

    moved, kept, problems, skipped_unref = {}, [], [], 0
    for e in entries(stem):
        off = int(e["offset"], 16)
        span = (off, off + e["raw_len"] + 1)
        text = texts.get(e["id"])
        if not text or e["status"] == "data" or e["id"] in en.ASM_OWNED_IDS:
            kept.append(span)
            continue
        try:
            if e["id"] in en.CARD_TITLES:
                data = en.card_title(text)
            elif e["id"] in en.RAW_ASCII_IDS:
                data = text.encode("ascii")
            else:
                data = en.encode(text)
        except ValueError as err:
            problems.append(f"{e['id']}: {err}")
            kept.append(span)
            continue
        if e["kind"] == "ptr":
            moved[off] = (e, data + b"\0")
            continue
        kept.append(span)
        room = e["max"] if e["kind"] == "inline" else e["raw_len"]
        if len(data) > room and e["kind"] == "unreferenced_text":
            skipped_unref += 1
            continue  # nothing in the code points at it, so it is never drawn: leave the Japanese
        if len(data) > room:
            problems.append(f"{e['id']}: {len(data)} bytes, the field holds {room}")
            continue
        put(rel, off, (data + b"\0").ljust(e["raw_len"] + 1, b"\0"), e["id"])
        if locs is not None:
            locs[e["id"]] = base + off

    # free space: the replaced strings, minus anything that stays
    free = []
    cuts = sorted(kept + [r for r in NON_TEXT_RANGES.get(stem, [])])
    for lo, hi in sorted((o, o + e["raw_len"] + 1) for o, (e, _) in moved.items()):
        if free and lo <= free[-1][1]:
            free[-1][1] = max(hi, free[-1][1])
        else:
            free.append([lo, hi])
    pieces = []
    for lo, hi in free:
        for a, b in cuts:
            if b <= lo or a >= hi:
                continue
            if a > lo:
                pieces.append([lo, a])
            lo = max(lo, b)
        if lo < hi:
            pieces.append([lo, hi])

    top = limit(stem, base)
    tail = None if top is None else append_start(stem) - base
    # Strings that don't fit go into the font file whole, the longest first; a dictionary code stays behind.
    # Not macros, which hold macros themselves: the engine keeps three levels of nesting over a wait.
    spillable = sorted({d for e, d in moved.values()
                        if d[0] == en.VWF and not re.search(r"\{(macro|str)|%", texts[e["id"]])}
                       - {d for e, d in moved.values() if re.search(r"\{(macro|str)|%", texts[e["id"]])},
                       key=lambda d: (len(d), d))  # by content on ties: set order would change with every build
    while True:
        places, end, over = pack({d for _, d in moved.values()}, pieces, tail, None if top is None else top - base)
        if over <= 0:
            break
        if not spillable or len(spillable[-1]) < 8 or not en.can_spill():
            problems.append(f"{stem}: {over} bytes too many")
            return problems
        long = spillable.pop()
        short = en.spill(long[:-1]) + b"\0"
        moved = {o: (e, short if d == long else d) for o, (e, d) in moved.items()}
    if tail is not None and places and max(places.values()) >= len(orig):
        buf.extend(bytes(((end + 3) & ~3) - len(buf)))

    for data, off in places.items():
        put(rel, off, data, "text")
    foreign = foreign_refs(stem)
    for off, (e, data) in moved.items():
        old, new = base + off, base + places[data]
        if locs is not None:
            locs[e["id"]] = new
        for path, r in [(rel, r) for r in e["refs"]] + foreign.get(off, []):
            src = original(path)
            if r["type"] == "word":
                o = int(r["off"], 16)
                assert struct.unpack_from("<I", src, o)[0] == old, (e["id"], r)
                put(path, o, struct.pack("<I", new), e["id"])
                continue
            hi_off, lo_off = int(r["lui_off"], 16), int(r["lo_off"], 16)
            hi, lo = struct.unpack_from("<I", src, hi_off)[0], struct.unpack_from("<I", src, lo_off)[0]
            signed = r["op"] != "ori"
            assert ((hi & 0xFFFF) << 16) + (lo & 0xFFFF) - (0x10000 if signed and lo & 0x8000 else 0) == old, e["id"]
            high = (new + (0x8000 if signed else 0)) >> 16
            put(path, hi_off, struct.pack("<I", hi & 0xFFFF0000 | high), e["id"])
            put(path, lo_off, struct.pack("<I", lo & 0xFFFF0000 | new & 0xFFFF), e["id"])
    if skipped_unref:
        print(f"insert: {stem}: skipped {skipped_unref} oversized unreferenced_text entries")
    return problems


def patch_font(archive):
    """Grow chunk 2 (the half-width font) of DATAMAIN.BIN."""
    n = struct.unpack_from("<I", archive)[0] & 0xFFFF
    offs = [*struct.unpack_from(f"<{n}I", archive, 4), len(archive)]
    chunks = [archive[a:b] for a, b in zip(offs, offs[1:])]
    chunks[2] = en.font_blob(chunks[2])
    out, pos = bytearray(archive[:4]), offs[0]
    for c in chunks:
        out += struct.pack("<I", pos)
        pos += len(c)
    return bytes(out + b"".join(chunks))


def assemble_patch(asm_path, data, in_key, out_key):
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp, "in.bin"), Path(tmp, "out.bin")
        src.write_bytes(data)
        r = subprocess.run([ARMIPS, ROOT / asm_path, "-erroronwarning", "-definelabel", "UNUSED", "0",
                            "-strequ", in_key, src.as_posix(), "-strequ", out_key, dst.as_posix()],
                           cwd=tmp, capture_output=True, text=True)
        if r.returncode or not dst.is_file():
            raise Misfit(f"armips ({asm_path}): " + r.stdout + r.stderr)
        return dst.read_bytes()


def assemble(exe):
    return assemble_patch("asm/vwf.asm", exe, "EXE_IN", "EXE_OUT")


def assemble_title(buf):
    return assemble_patch("asm/title.asm", buf, "TITLE_IN", "TITLE_OUT")


def build_files(texts, locs=None):
    """texts = {id: English}. Returns ({tree path: bytes}, write log)."""
    patches = {t[1]: bytearray(original(t[1])) for t in TARGETS}
    log, problems = [], []
    en.spilled.clear()
    for rel, addr, old, new in WIDER:
        off = addr - next(t[2] for t in TARGETS if t[1] == rel)
        assert struct.unpack_from("<I", original(rel), off)[0] == old, hex(addr)
        struct.pack_into("<I", patches[rel], off, new)
        log.append((rel, off, struct.pack("<I", old), struct.pack("<I", new), "wider window"))
    for stem, *_ in TARGETS:
        problems += insert_file(stem, texts, patches, log, locs)
    if problems:
        raise Misfit("\n".join(problems[:40]) + f"\n{len(problems)} problems")
    out = {rel: bytes(b) for rel, b in patches.items()}
    out[EXE] = assemble(out[EXE])
    out[TITLE] = assemble_title(out[TITLE])
    out[FONT] = patch_font(original(FONT))
    out = gfx.files(out)
    return {rel: b for rel, b in out.items() if b != original(rel)}, log


def english():
    return {e["id"]: fit.layout(e["id"], e["en"])
            for stem, *_ in TARGETS for e in entries(stem) if e["en"] and e["status"] != "data"}


FILLER = "The quick brown fox jumps over the lazy dog while five boxing wizards pack my box with liquor jugs. "


def marker(e, line_px=None):
    """The entry's own structure with every line replaced by filler; the first line starts with the id's offset.
    Lines are as wide as the Japanese, or line_px wide."""
    out, first = [], True
    text = re.sub(r"\{(half|full|hira|kata)\}|\[81\]\[40\]", "", e["jp"])
    text = re.sub(r"\{(hsp|ellip)\}|(?:\[[0-9A-F]{2}\]){2}", "あ", text)
    pos = 0
    for m in [*TOKEN_RE.finditer(text), None]:
        run = text[pos:m.start() if m else len(text)]
        if run:
            room = line_px or 12 * len(run)
            word = "<%x> " % int(e["offset"], 16) if first else ""
            first = False
            for ch in FILLER * 4:
                if en.width(word + ch) > room:
                    break
                word += ch
            out.append(word if en.width(word) <= room or not word.startswith("<") else word.strip())
        if not m:
            break
        if m[1] not in en.JP_ONLY and m[3] is None:
            out.append(m[0])
        pos = m.end()
    return "".join(out)


def markers(line_px=None, skip=()):
    en.set_dict([w + " " for w in FILLER.split()])
    return {e["id"]: marker(e, line_px) for stem, *_ in TARGETS for e in entries(stem)
            if e["status"] != "data" and e["kind"] == "ptr" and e["id"] not in skip}
