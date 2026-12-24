"""Extract all text strings from SLPS_008.58 and MOD/*.BIN into script/*.json.

Design:
- Uses tools/codec.py (stateful 0x80028a50 decoder/encoder backed by tbl/jp*.tbl).
- Walks strings respecting verified control-code argument lengths (so 0x00 arg bytes inside
  {macro:00}, {delay:00}, {color:00}, {c10:00}, {int:00}, {idxint:00}, {c16:00} never truncate!).
- Collects ALL references targeting each string:
    - 32-bit pointer words inside data/sdata (and rodata)
    - MIPS lui + addiu/ori/load/store pairs inside .text
    - Inline fixed-width struct fields (BTL.BIN battle character/monster tables)
- Also sweeps uncovered gaps inside data/sdata for any Japanese string not reached by a ref
  (recorded as kind="unreferenced_text" so nothing can hide).
- Never clobbers existing translations: preserves existing `en`, `status` overrides, and `notes`
  when updating, or skips existing files unless --force / --update is passed.
"""
import argparse
import json
import re
import struct
from pathlib import Path

from codec import default_codec

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work/tree"
SCRIPT_DIR = ROOT / "script"

# Verified file definitions: (out_stem, rel_path, ram_base, data_ranges, code_ranges)
# ram_base is the RAM address corresponding to file offset 0.
TARGETS = [
    ("slps",   "SLPS_008.58",   0x8000F800, [(0x000800, 0x00BE10), (0x057330, 0x0575EA)], [(0x00BE10, 0x056550)]),
    ("game",   "MOD/GAME.BIN",  0x800A3000, [(0x000000, 0x004458)], [(0x004458, 0x0226E0)]),
    ("title",  "MOD/TITLE.BIN", 0x800A3000, [(0x000000, 0x002D50)], [(0x002D50, 0x01393C)]),
    ("gopen",  "MOD/GOPEN.BIN", 0x800B6000, [(0x000000, 0x000830)], [(0x000830, 0x000DD0)]),
    ("final",  "MOD/FINAL.BIN", 0x800CA000, [(0x000000, 0x00292C)], [(0x00292C, 0x00ACDC)]),
    # GMAIN and GSUB keep a few more strings between the tables behind .text. Only the strings are listed: read as
    # text, the tables around them give false hits. The other overlays have none there (GAME's are unused leftovers).
    ("gmain",  "MOD/GMAIN.BIN", 0x800CA000,
     [(0x000000, 0x018E08), (0x035504, 0x035529), (0x035534, 0x035544), (0x035640, 0x0356E8), (0x0357C4, 0x035824),
      (0x035BB4, 0x035BE6)], [(0x018E08, 0x035404)]),
    ("gsub",   "MOD/GSUB.BIN",  0x800CA000,
     [(0x000000, 0x006C9C), (0x01C660, 0x01C76C), (0x01C904, 0x01C98B), (0x01C9CC, 0x01CA8F), (0x01CB24, 0x01CB39),
      (0x01CB74, 0x01CBA1)], [(0x006C9C, 0x01B498)]),
    ("test2",  "MOD/TEST2.BIN", 0x800CA000, [(0x000000, 0x000B44)], [(0x000B44, 0x0046D0)]),
    ("wedd",   "MOD/WEDD.BIN",  0x800CA000, [(0x000000, 0x000BE4)], [(0x000BE4, 0x00332C)]),
    ("wend",   "MOD/WEND.BIN",  0x800CA000, [(0x000000, 0x008990)], [(0x008990, 0x015F40)]),
    ("world",  "MOD/WORLD.BIN", 0x800CA000, [(0x000000, 0x000C24)], [(0x000C24, 0x001B14)]),
    ("yaroh",  "MOD/YAROH.BIN", 0x800CA000, [(0x000000, 0x0032D8)], [(0x0032D8, 0x00B044)]),
    ("anisu",  "MOD/ANISU.BIN", 0x800E7000, [(0x000000, 0x0007FC)], [(0x0007FC, 0x002B7C)]),
    ("btl",    "MOD/BTL.BIN",   0x800E7000, [(0x000000, 0x00398C)], [(0x00398C, 0x01544C)]),
    ("hokora", "MOD/HOKORA.BIN",0x800E7000, [(0x000000, 0x000B38)], [(0x000B38, 0x003DE4)]),
    ("kozan",  "MOD/KOZAN.BIN", 0x800E7000, [(0x000000, 0x00145C)], [(0x00145C, 0x005B0C)]),
    ("major",  "MOD/MAJOR.BIN", 0x800E7000, [(0x000000, 0x002678)], [(0x002678, 0x00839C)]),
    ("nepti",  "MOD/NEPTI.BIN", 0x800E7000, [(0x000000, 0x001574)], [(0x001574, 0x005ED0)]),
    ("nigyo",  "MOD/NIGYO.BIN", 0x800E7000, [(0x000000, 0x0018F4)], [(0x0018F4, 0x005B10)]),
    ("sedoh",  "MOD/SEDOH.BIN", 0x800E7000, [(0x000000, 0x000BFC)], [(0x000BFC, 0x003D70)]),
    ("stebi",  "MOD/STEBI.BIN", 0x800E7000, [(0x000000, 0x000928)], [(0x000928, 0x002C10)]),
    ("tenku",  "MOD/TENKU.BIN", 0x800E7000, [(0x000000, 0x000904)], [(0x000904, 0x003D10)]),
    ("yosei",  "MOD/YOSEI.BIN", 0x800E7000, [(0x000000, 0x000FE8)], [(0x000FE8, 0x004340)]),
]

# Inline fixed-width struct string tables discovered in module tails (outside .data).
# Format: stem -> list of (start_off, count, stride, field_len, note)
INLINE_TABLES = {
    "btl": [
        (0x1585E, 2,  0x8C, 32, "battle test fighter name"),
        (0x17A88, 58, 0x4C, 19, "battle character/monster name (followed by ASCII .BIN filename)"),
    ],
}

# Verified non-text pointer ranges (jump tables, font maps, etc.) to never treat as strings.
NON_TEXT_RANGES = {
    "slps": [
        (0x000800, 0x0010B0),  # jump tables / lookup tables / font offset tables
        (0x040AC8, 0x0502E0),  # EXE rodata pointer tables (scan targets, not entries)
    ],
    # Work buffers (0x800b8bf4 clears the first). The file holds stray copies of GMAIN lines there, never drawn.
    "game": [(0x0258A8, 0x02612C)],
}

# Extra pointer-table scan ranges: for MOD/*.BIN, we automatically scan all non-code bytes
# (both .data and trailing pointer tables after .text). SLPS_008.58 also has rodata tables.
EXTRA_WORD_REF_RANGES = {
    "slps": [(0x000800, 0x0575EA)],
}

OP_NAMES = {
    0x09: "addiu",
    0x0D: "ori",
    0x20: "lb",
    0x21: "lh",
    0x23: "lw",
    0x24: "lbu",
    0x25: "lhu",
    0x28: "sb",
    0x29: "sh",
    0x2B: "sw",
}

ASCII_FILENAME_RE = re.compile(r"^[A-Za-z0-9_\\/.:%*\-+ ]+$")
JP_CHAR_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff\u3000-\u303f\uff01-\uff60]")


def in_ranges(val: int, ranges: list[tuple[int, int]]) -> bool:
    return any(lo <= val < hi for lo, hi in ranges)


def scan_refs(buf: bytes, ram_base: int, data_ranges: list[tuple[int, int]],
              code_ranges: list[tuple[int, int]], word_ref_ranges: list[tuple[int, int]] | None = None):
    """Return dict: target_file_off -> list of ref dicts."""
    refs: dict[int, list[dict]] = {}
    ram_ranges = [(ram_base + lo, ram_base + hi) for lo, hi in data_ranges]

    # 1. 32-bit aligned word pointers inside data (and any extra pointer-table ranges)
    w_ranges = word_ref_ranges if word_ref_ranges is not None else data_ranges
    for lo, hi in w_ranges:
        start = (lo + 3) & ~3
        end = hi & ~3
        for o in range(start, min(end, len(buf) - 3), 4):
            w = struct.unpack_from("<I", buf, o)[0]
            if in_ranges(w, ram_ranges):
                toff = w - ram_base
                refs.setdefault(toff, []).append({
                    "type": "word",
                    "off": f"0x{o:06x}",
                    "addr": f"0x{ram_base + o:08x}",
                })

    # 2. MIPS lui + addiu/ori/load/store pairs inside code_ranges
    # Keep last lui per reg for up to 32 instructions (128 B) — catches branch-interleaved refs too.
    # Clobber on jal only for caller-saved regs, and clobber dst reg on writes that aren't from lui.
    for lo, hi in code_ranges:
        last_lui: dict[int, tuple[int, int]] = {}
        end = min(hi, len(buf) - 3)
        for o in range(lo, end, 4):
            insn = struct.unpack_from("<I", buf, o)[0]
            op = insn >> 26
            rs = (insn >> 21) & 0x1F
            rt = (insn >> 16) & 0x1F
            imm = insn & 0xFFFF
            simm = imm - 0x10000 if imm & 0x8000 else imm
            if op == 0x0F:  # lui
                if 0x8001 <= imm <= 0x8020:
                    last_lui[rt] = (imm << 16, o)
                else:
                    last_lui.pop(rt, None)
            elif op in OP_NAMES:
                if rs in last_lui:
                    lui_hi, lui_o = last_lui[rs]
                    if o - lui_o <= 128:
                        addr = (lui_hi + imm) if op == 0x0D else (lui_hi + simm)
                        if in_ranges(addr, ram_ranges):
                            toff = addr - ram_base
                            refs.setdefault(toff, []).append({
                                "type": "lui",
                                "lui_off": f"0x{lui_o:06x}",
                                "lo_off": f"0x{o:06x}",
                                "op": OP_NAMES[op],
                            })
                if op in (0x09, 0x0D, 0x20, 0x21, 0x23, 0x24, 0x25) and rt != rs:
                    last_lui.pop(rt, None)
                elif op in (0x09, 0x0D) and rt == rs:
                    # e.g. addiu $a0, $a0, lo consumed the lui high half
                    last_lui.pop(rt, None)
            elif op == 0x00:
                rd = (insn >> 11) & 0x1F
                if rd != 0:
                    last_lui.pop(rd, None)
            elif op == 0x03:  # jal
                for r in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 24, 25):
                    last_lui.pop(r, None)
    return refs


def read_cstr_with_ctrl(buf: bytes, start: int, limit: int, codec) -> tuple[bytes, int] | None:
    """Walk from start to terminating 0x00 respecting control-code arg counts.
    Returns (raw_without_nul, end_pos_after_nul) or None if no NUL within limit."""
    i = start
    stop = min(limit, len(buf))
    while i < stop:
        b = buf[i]
        if b == 0:
            return buf[start:i], i + 1
        if b in codec.ctrl_dec and b not in (0x60, 0x7A, 0xA0):
            _, argc = codec.ctrl_dec[b]
            if i + 1 + argc > stop:
                return None
            i += 1 + argc
            continue
        if (0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFF) and i + 1 < stop:
            i += 2
            continue
        i += 1
    return None


def looks_like_text(raw: bytes, codec, stem: str, off: int) -> tuple[bool, str, str]:
    """Classify a NUL-terminated byte sequence.
    Returns (is_valid_string, status, note) where status is 'todo' or 'data'.
    """
    if not raw:
        return False, "data", "empty"
    if in_ranges(off, NON_TEXT_RANGES.get(stem, [])):
        return False, "data", "non_text_range"

    # Decode with exact codec
    decoded = codec.decode(raw)
    vis = codec.visible_text(decoded)

    # Check raw hex escape ratio (escaped bytes `[XX]` usually indicate binary tables/structs)
    escapes = re.findall(r"\[[0-9A-F]{2}\]", decoded)
    # Single-byte JIS pairs intentionally escaped as [HH][LL] (e.g. redundant SJIS) are still valid text!
    n_bytes = len(raw)

    # Check if purely printable ASCII (filenames, printf debug, memory-card IDs, format strings)
    if all(0x20 <= b <= 0x7E or b in (0x0A, 0x0D, 0x09) for b in raw):
        s = raw.decode("ascii", "replace")
        # Memory card IDs and file paths must never be translated
        if s.startswith("BISLPS-") or "\\" in s or ".BIN" in s or ".STR" in s or ".XA" in s or ".WAV" in s:
            return True, "data", f"id_or_path: {s}"
        if s in ("<NULL>", "sim:con", "OK", "NG"):
            return True, "data", f"system_literal: {s}"
        if "%" in s or s.startswith("0x"):
            # Could be printf format string or game UI format — keep pure debug/printf flagged for review
            if any(k in s for k in ("error", "ERROR", "fail", "FAIL", "debug", "DEBUG", "gsub", "cd:", "NOT FOUND")):
                return True, "data", f"debug_ascii: {s}"
            return True, "data", f"ascii_format: {s}"
        if len(s) >= 2 and ASCII_FILENAME_RE.match(s):
            # Some ASCII labels are real UI (e.g. "HP", "MP", "LV", "YES", "NO"), others are debug.
            # Mark short/debug ASCII as data with clear note so reviewer/translator sees it.
            if s.endswith(".c") or s.endswith(".h") or "_" in s or "=" in s:
                return True, "data", f"debug_ascii: {s}"
            if len(s) <= 20:
                return True, "data", f"ascii_label: {s}"
        return False, "data", "binary_or_ascii_noise"

    # Reject obvious binary/pointer noise: strings with lots of escapes AND no real JP chars
    has_jp = bool(JP_CHAR_RE.search(vis))
    # Count raw [XX] escapes that are NOT valid SJIS redundant kana/punct
    bad_esc = 0
    i = 0
    while i < n_bytes:
        b = raw[i]
        if b in (0x60, 0x7A, 0xA0):
            i += 1
            continue
        if b in codec.ctrl_dec:
            _, argc = codec.ctrl_dec[b]
            i += 1 + argc
            continue
        if (0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFF) and i + 1 < n_bytes:
            pair = raw[i : i + 2]
            if pair not in codec.sjis_dec:
                bad_esc += 1
            i += 2
            continue
        if b >= 0xE0 or b == 0x80:
            bad_esc += 1
        i += 1

    if bad_esc > 0:
        return False, "data", "invalid_bytes"

    # If a 4-byte chunk happens to end with 0x80 (PSX RAM pointer high byte), skip!
    if n_bytes >= 3 and raw[-1] == 0x80 and not has_jp:
        return False, "data", "pointer_like"

    if has_jp:
        # Check for short false-positive table bytes decoding as 1-byte kana (e.g. 0xB0, 0xC0)
        # Real short strings referenced by code/tables in JP have meaningful chars or control codes.
        # Full-width digits only (SLPS calendar table "３１".."　１") -> keep as data!
        stripped = vis.replace("\u3000", "").strip()
        if stripped and all("０" <= ch <= "９" for ch in stripped):
            return True, "data", "fullwidth_number"
        # Single katakana/hiragana with no controls can still be a real button/label, keep it!
        return True, "todo", ""

    # The credits draw raw Shift-JIS (quotes, ・, （Ｃ）) that the game codec only shows as escapes
    if stem == "wedd" and raw[0] in range(0x81, 0x99) and raw.decode("shift_jis", "replace").strip("\u3000"):
        return True, "todo", ""

    # Contains only controls/spaces/digits/punctuation (e.g. "%s" with control prefix, "0", etc.)
    if escapes and not has_jp:
        return False, "data", "escapes_only"
    if vis.strip() and any(ch.isdigit() or ch.isalpha() for ch in vis):
        return True, "data", "format_or_num"
    return False, "data", "no_visible_text"


def is_clean_unreferenced_jp(raw: bytes, codec) -> bool:
    """Stricter filter for unreferenced gap scanning so numeric tables aren't dumped as garbage."""
    if len(raw) < 4:
        return False
    # Must contain at least 2 valid Shift-JIS chars or control code + kana
    sjis_count = 0
    kana_count = 0
    i = 0
    while i < len(raw):
        b = raw[i]
        if b in (0x60, 0x7A):
            i += 1
            continue
        if b in codec.ctrl_dec:
            if b in (0x01, 0x02, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0C, 0x0D, 0x0E, 0x10, 0x11, 0x12, 0x13, 0x14, 0x15, 0x16, 0x1F):
                _, argc = codec.ctrl_dec[b]
                i += 1 + argc
                continue
            return False
        if (0x81 <= b <= 0x9F or 0xE0 <= b <= 0xEA) and i + 1 < len(raw):
            pair = raw[i : i + 2]
            if pair not in codec.sjis_dec:
                return False
            w = (b << 8) | raw[i + 1]
            if not (0x8140 <= w <= 0x8396 or 0x889F <= w <= 0x9872):
                return False
            sjis_count += 1
            if 0x829F <= w <= 0x8396:
                kana_count += 1
            i += 2
            continue
        if 0xA1 <= b <= 0xDF:
            kana_count += 1
            i += 1
            continue
        if 0x20 <= b <= 0x79:
            i += 1
            continue
        return False
    # Reject obvious repetitive table noise (e.g. FINAL/YAROH binary structs containing 0x07/0x08 0x00 pairs)
    if raw.count(b"\x08\x00") >= 3 or raw.count(b"\x07\x00") >= 2:
        return False
    # Require either >=2 SJIS chars with real JP content, OR >=3 kana chars, and avoid repeated identical bytes
    if len(set(raw)) <= 1:
        return False
    return (sjis_count >= 2) or (kana_count >= 3 and sjis_count >= 1)


def non_code_ranges(file_len: int, code_ranges: list[tuple[int, int]]) -> list[tuple[int, int]]:
    out = []
    cur = 0
    for s, e in sorted(code_ranges):
        if s > cur:
            out.append((cur, s))
        cur = max(cur, e)
    if cur < file_len:
        out.append((cur, file_len))
    return out


def extract_target(stem: str, rel_path: str, ram_base: int, data_ranges, code_ranges, codec):
    buf = (TREE / rel_path).read_bytes()
    word_ranges = EXTRA_WORD_REF_RANGES.get(stem) or non_code_ranges(len(buf), code_ranges)
    refs_map = scan_refs(buf, ram_base, data_ranges, code_ranges, word_ref_ranges=word_ranges)

    entries_by_off: dict[int, dict] = {}
    covered: list[tuple[int, int]] = []  # [start, end) including trailing NUL

    # 1. Extract every valid string pointed to by a word pointer or lui pair
    # Keep track of data range bounds for each offset
    def range_end_for(off: int) -> int | None:
        for lo, hi in data_ranges:
            if lo <= off < hi:
                return hi
        return None

    for off in sorted(refs_map.keys()):
        r_end = range_end_for(off)
        if r_end is None:
            continue
        res = read_cstr_with_ctrl(buf, off, r_end, codec)
        if res is None:
            continue
        raw, end_after_nul = res
        ok, status, note = looks_like_text(raw, codec, stem, off)
        if not ok:
            continue
        # Ensure we didn't get referenced only by garbage pointers inside a string we already extracted
        # (Wait: suffix sharing IS legal in C compilers, so keep all valid shared strings too!)
        jp = codec.decode(raw)
        entry = {
            "id": f"{stem.upper()}_{off:06X}",
            "file": rel_path,
            "offset": f"0x{off:06x}",
            "addr": f"0x{ram_base + off:08x}",
            "raw_len": len(raw),
            "max": None,
            "kind": "ptr",
            "refs": refs_map[off],
            "jp": jp,
            "en": "",
            "status": status,
        }
        if note:
            entry["notes"] = note
        entries_by_off[off] = entry
        covered.append((off, end_after_nul))

    # Build merged covered ranges to find uncovered gaps
    def merge_ranges(spans):
        if not spans:
            return []
        spans = sorted(spans)
        out = [list(spans[0])]
        for s, e in spans[1:]:
            if s <= out[-1][1]:
                if e > out[-1][1]:
                    out[-1][1] = e
            else:
                out.append([s, e])
        return [(s, e) for s, e in out]

    merged = merge_ranges(covered)

    # 2. Sweep uncovered gaps inside data_ranges for any valid Japanese strings without a detected ref
    for lo, hi in data_ranges:
        if in_ranges(lo, NON_TEXT_RANGES.get(stem, [])):
            continue
        # Walk gaps
        gaps = []
        cur = lo
        for s, e in merged:
            if e <= cur:
                continue
            if s >= hi:
                break
            if s > cur:
                gaps.append((cur, min(s, hi)))
            cur = max(cur, e)
        if cur < hi:
            gaps.append((cur, hi))

        for gs, ge in gaps:
            pos = gs
            while pos < ge:
                # Skip padding zeros
                if buf[pos] == 0:
                    pos += 1
                    continue
                if in_ranges(pos, NON_TEXT_RANGES.get(stem, [])):
                    pos += 1
                    continue
                res = read_cstr_with_ctrl(buf, pos, ge, codec)
                if res is None:
                    break
                raw, end_after_nul = res
                if is_clean_unreferenced_jp(raw, codec):
                    ok, status, note = looks_like_text(raw, codec, stem, pos)
                    if ok and status == "todo":
                        jp = codec.decode(raw)
                        # Deduplicate if an existing entry already covers this exact offset
                        if pos not in entries_by_off:
                            entry = {
                                "id": f"{stem.upper()}_{pos:06X}",
                                "file": rel_path,
                                "offset": f"0x{pos:06x}",
                                "addr": f"0x{ram_base + pos:08x}",
                                "raw_len": len(raw),
                                "max": None,
                                "kind": "unreferenced_text",
                                "refs": [],
                                "jp": jp,
                                "en": "",
                                "status": "todo",
                                "notes": "no direct word/lui ref found; verify caller before relocating",
                            }
                            entries_by_off[pos] = entry
                        pos = end_after_nul
                        continue
                pos = end_after_nul

    # 3. Inline fixed-width struct string tables (e.g. BTL.BIN monster/character names)
    for start_off, count, stride, field_len, note in INLINE_TABLES.get(stem, []):
        for idx in range(count):
            off = start_off + idx * stride
            field = buf[off : off + field_len]
            nul = field.find(b"\x00")
            raw = field if nul == -1 else field[:nul]
            if not raw:
                continue
            jp = codec.decode(raw)
            entries_by_off[off] = {
                "id": f"{stem.upper()}_{off:06X}",
                "file": rel_path,
                "offset": f"0x{off:06x}",
                "addr": f"0x{ram_base + off:08x}",
                "raw_len": len(raw),
                "max": field_len - 1,
                "kind": "inline",
                "refs": [{"type": "inline", "stride": stride, "field_len": field_len, "index": idx}],
                "jp": jp,
                "en": "",
                "status": "todo",
                "notes": note,
            }

    nontext = {}
    for line in (SCRIPT_DIR / "nontext.txt").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            sid, why, _ = line.split("\t", 2)
            nontext[sid] = why
    for e in entries_by_off.values():
        if e["id"] in nontext:
            e["status"], e["notes"] = "data", nontext[e["id"]]
    return [entries_by_off[k] for k in sorted(entries_by_off)]


def merge_existing(new_entries: list[dict], old_path: Path) -> list[dict]:
    """Preserve existing translations, notes, and user status overrides by ID."""
    old_entries = json.loads(old_path.read_text(encoding="utf-8"))
    by_id = {e["id"]: e for e in old_entries}
    for e in new_entries:
        old = by_id.get(e["id"])
        if not old:
            continue
        if old.get("en"):
            e["en"] = old["en"]
        if old.get("status") not in (None, "", "todo") and e.get("status") == "todo":
            e["status"] = old["status"]
        elif old.get("en") and old.get("status"):
            e["status"] = old["status"]
        if old.get("notes") and not e.get("notes"):
            e["notes"] = old["notes"]
    return new_entries


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--force", action="store_true", help="Overwrite existing script/*.json completely")
    ap.add_argument("--update", action="store_true", help="Re-extract while preserving existing `en` fields")
    ap.add_argument("--only", nargs="*", help="Only extract specified stems (e.g. gmain btl)")
    args = ap.parse_args()

    codec = default_codec()
    SCRIPT_DIR.mkdir(parents=True, exist_ok=True)
    only = set(args.only) if args.only else None

    total_entries = 0
    total_todo = 0
    total_data = 0
    total_unref = 0

    print(f"{'stem':8s} {'total':6s} {'todo':6s} {'data':6s} {'unref':6s} {'inline':6s}")
    for stem, rel_path, ram_base, data_ranges, code_ranges in TARGETS:
        if only and stem not in only:
            continue
        out_path = SCRIPT_DIR / f"{stem}.json"
        if out_path.exists() and not (args.force or args.update):
            print(f"{stem:8s} (exists, skipped; use --update or --force)")
            continue
        entries = extract_target(stem, rel_path, ram_base, data_ranges, code_ranges, codec)
        if out_path.exists() and args.update and not args.force:
            entries = merge_existing(entries, out_path)
        out_path.write_text(
            json.dumps(entries, indent=1, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        n_todo = sum(1 for e in entries if e["status"] == "todo")
        n_data = sum(1 for e in entries if e["status"] == "data")
        n_unref = sum(1 for e in entries if e["kind"] == "unreferenced_text")
        n_inline = sum(1 for e in entries if e["kind"] == "inline")
        total_entries += len(entries)
        total_todo += n_todo
        total_data += n_data
        total_unref += n_unref
        print(f"{stem:8s} {len(entries):6d} {n_todo:6d} {n_data:6d} {n_unref:6d} {n_inline:6d}")

    print(f"{'TOTAL':8s} {total_entries:6d} {total_todo:6d} {total_data:6d} {total_unref:6d}")


if __name__ == "__main__":
    main()
