"""Generate tbl/jp.tbl, tbl/jp_kata.tbl, and tbl/jp_half.tbl from work/tree/SLPS_008.58.

Verified tables in SLPS_008.58:
- 0x80010ac0: control code jump table 0x01..0x1f (arg counts verified in 0x80028498)
- 0x80010b40: u16[0x20..0xdf] full-width / hiragana bank (0x80066b2d == 1)
- 0x80010b80: u16[0x61..0x7a] voiced katakana bank (0x80066b2d == 0)
- 0x80010bc0: u16[0xa0..0xdf] katakana bank (0x80066b2d == 0)
- 0x80028a50: special single-byte intercepts 0x60 (half space), 0x7a (ellipsis), 0xa0 (0xffa4)
"""
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXE_PATH = ROOT / "work/tree/SLPS_008.58"
TBL_DIR = ROOT / "tbl"

# Control codes 0x00..0x1f: (name, argc) — verified from 0x80028498
CTRL_CODES = {
    0x00: ("end", 0),
    0x01: ("hira", 0),
    0x02: ("kata", 0),
    0x03: ("suppress", 0),
    0x04: ("half", 0),
    0x05: ("full", 0),
    0x06: ("choice", 0),
    0x07: ("cx", 1),
    0x08: ("cy", 1),
    0x09: ("wait", 0),
    0x0A: ("page", 0),
    0x0B: ("c0b", 0),
    0x0C: ("delay", 1),
    0x0D: ("nl", 0),
    0x0E: ("color", 1),
    0x0F: ("c0f", 0),
    0x10: ("c10", 1),
    0x11: ("int", 1),
    0x12: ("str", 0),
    0x13: ("idxint", 1),
    0x14: ("c14", 0),
    0x15: ("prince", 0),
    0x16: ("c16", 1),
    0x17: ("c17", 0),
    0x18: ("c18", 0),
    0x19: ("c19", 0),
    0x1A: ("c1a", 0),
    0x1B: ("c1b", 0),
    0x1C: ("c1c", 0),
    0x1D: ("c1d", 0),
    0x1E: ("c1e", 0),
    0x1F: ("macro", 1),
}

# Half-width punctuation / kana mapped directly by DATAMAIN[2] in width_mode == 1.
# 0x20..0x5f are standard ASCII; 0xa1..0xdf share the same single-byte JIS X 0201 / game kana order
# as 0x80010b40[0xa1..0xdf] (and voiced 0x61..0x79).
SPECIAL_BYTES = {
    0x60: "{hsp}",
    0x7A: "{ellip}",
    0xA0: "{a0}",
}


def va_off(va: int) -> int:
    return va - 0x80010000 + 0x800


def dec_sjis_u16(w: int) -> str | None:
    if w == 0:
        return None
    raw = bytes([w >> 8, w & 0xFF])
    try:
        ch = raw.decode("cp932")
    except UnicodeDecodeError:
        return None
    if len(ch) != 1:
        return None
    return ch


def fmt_val(ch: str) -> str:
    return r"\s" if ch == " " else ch


def write_tbl(path: Path, header: list[str], entries: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join([*(f"# {h}" for h in header), "", *entries, ""])
    path.write_text(text, encoding="utf-8", newline="\n")


def generate() -> None:
    exe = EXE_PATH.read_bytes()

    ctrl_lines = [
        f"{code:02X}={{{name}:{argc}}}" if argc else f"{code:02X}={{{name}}}"
        for code, (name, argc) in sorted(CTRL_CODES.items())
    ]

    # Collect full-width mode, bank=1 (hiragana) — base jp.tbl
    fw_hira = []
    for b in range(0x20, 0x60):
        w = struct.unpack_from("<H", exe, va_off(0x80010B40 + b * 2))[0]
        ch = dec_sjis_u16(w)
        if ch:
            fw_hira.append(f"{b:02X}={fmt_val(ch)}")
    fw_hira.append(f"60={SPECIAL_BYTES[0x60]}")
    for b in range(0x61, 0x7A):
        w = struct.unpack_from("<H", exe, va_off(0x80010B40 + b * 2))[0]
        ch = dec_sjis_u16(w)
        if ch:
            fw_hira.append(f"{b:02X}={fmt_val(ch)}")
    fw_hira.append(f"7A={SPECIAL_BYTES[0x7A]}")
    fw_hira.append(f"A0={SPECIAL_BYTES[0xA0]}")
    for b in range(0xA1, 0xE0):
        w = struct.unpack_from("<H", exe, va_off(0x80010B40 + b * 2))[0]
        ch = dec_sjis_u16(w)
        if ch:
            fw_hira.append(f"{b:02X}={fmt_val(ch)}")

    # Note: 0xA0 and 0xA5 both decode to '・' in SLPS_008.58; 0xA0 is intercepted first as {a0}.
    # Katakana bank (bank=0) single-byte mappings
    kata_lines = []
    for b in range(0x61, 0x7A):
        w = struct.unpack_from("<H", exe, va_off(0x80010B80 + b * 2))[0]
        ch = dec_sjis_u16(w)
        if ch:
            kata_lines.append(f"{b:02X}={fmt_val(ch)}")
    for b in range(0xA1, 0xE0):
        w = struct.unpack_from("<H", exe, va_off(0x80010BC0 + b * 2))[0]
        ch = dec_sjis_u16(w)
        if ch:
            kata_lines.append(f"{b:02X}={fmt_val(ch)}")

    # Half-width mode (width_mode=1) single-byte ASCII + punctuation
    half_lines = []
    for b in range(0x20, 0x60):
        half_lines.append(f"{b:02X}={fmt_val(chr(b))}")
    for b in range(0xA1, 0xE0):
        w = struct.unpack_from("<H", exe, va_off(0x80010B40 + b * 2))[0]
        ch = dec_sjis_u16(w)
        if ch:
            half_lines.append(f"{b:02X}={fmt_val(ch)}")

    # Valid Shift-JIS 2-byte characters supported by SLPS_008.58 font table (0x81..0x83, 0x88..0x98,
    # plus standard extended JIS rows up to 0x9F/0xEA).
    sjis_lines = []
    lead_ranges = list(range(0x81, 0xA0)) + list(range(0xE0, 0xEB))
    for c1 in lead_ranges:
        for c2 in range(0x40, 0xFD):
            if c2 == 0x7F:
                continue
            raw = bytes([c1, c2])
            try:
                ch = raw.decode("cp932")
            except UnicodeDecodeError:
                continue
            # Ensure canonical cp932 roundtrip (avoid IBM/NEC duplicate aliases shadowing standard SJIS)
            if len(ch) != 1:
                continue
            if ch.encode("cp932") != raw:
                continue
            # Skip private-use / undefined characters
            if 0xE000 <= ord(ch) <= 0xF8FF:
                continue
            sjis_lines.append(f"{c1:02X}{c2:02X}={fmt_val(ch)}")

    write_tbl(
        TBL_DIR / "jp.tbl",
        [
            "Next King: Koi no Sennen Oukoku (PS1, SLPS-00858) - base table (full-width, bank=1 hiragana)",
            "Generated by tools/make_tbl.py from SLPS_008.58 (0x80010ac0, 0x80010b40, 0x80028a50).",
            "Special bytes 0x60 ({hsp}), 0x7A ({ellip}), 0xA0 ({a0}) are intercepted before width_mode dispatch.",
        ],
        [
            "# Control codes (0x00..0x1f)",
            *ctrl_lines,
            "",
            "# Single-byte full-width / hiragana bank (0x20..0xdf)",
            *fw_hira,
            "",
            "# 2-byte Shift-JIS (cp932 canonical pairs)",
            *sjis_lines,
        ],
    )
    write_tbl(
        TBL_DIR / "jp_kata.tbl",
        [
            "Next King (SLPS-00858) - bank=0 katakana overrides (0x80010b80, 0x80010bc0)",
            "Generated by tools/make_tbl.py; active after {kata} (0x02) in full-width mode.",
        ],
        kata_lines,
    )
    write_tbl(
        TBL_DIR / "jp_half.tbl",
        [
            "Next King (SLPS-00858) - width_mode=1 half-width single-byte table (DATAMAIN[2])",
            "Generated by tools/make_tbl.py; active after {half} (0x04).",
        ],
        half_lines,
    )
    print(f"wrote tbl/jp.tbl ({len(ctrl_lines)} ctrl, {len(fw_hira)} 1B, {len(sjis_lines)} SJIS)")
    print(f"wrote tbl/jp_kata.tbl ({len(kata_lines)} entries)")
    print(f"wrote tbl/jp_half.tbl ({len(half_lines)} entries)")


if __name__ == "__main__":
    generate()
