"""Annotated MIPS listing of the EXE or an overlay: resolves $gp and lui/addiu addresses, marks branch targets,
shows script strings.

    python -X utf8 tools/debug/mips.py slps 80027910 80027c0c > out.txt
    python -X utf8 tools/debug/mips.py --callers 80028a50       # every jal, in every binary
"""
import json
import struct
import sys
from pathlib import Path

import capstone

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from extract import TARGETS, TREE  # noqa: E402

GP = 0x80066A70
T = {t[0]: t for t in TARGETS}


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def listing(stem, lo, hi):
    _, rel, base, _, _ = T[stem]
    buf = (TREE / rel).read_bytes()
    strings = {}
    for f in {stem, "slps"}:
        for e in json.loads((ROOT / f"script/{f}.json").read_text(encoding="utf-8")):
            strings[int(e["addr"], 16)] = e["jp"][:40]
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_LITTLE_ENDIAN)
    words = [(a, struct.unpack_from("<I", buf, a - base)[0]) for a in range(lo, hi, 4)]
    targets = set()
    for a, w in words:
        op = w >> 26
        if op in (1, 4, 5, 6, 7):
            targets.add(a + 4 + s16(w & 0xFFFF) * 4)
        elif op == 2:
            targets.add((a & 0xF0000000) | (w & 0x3FFFFFF) << 2)
    lui = {}
    for a, w in words:
        op, rs, rt, imm = w >> 26, w >> 21 & 31, w >> 16 & 31, w & 0xFFFF
        note = ""
        if op == 0x0F:
            lui[rt] = imm << 16
        elif op in (9, 13) or op >= 0x20:
            v = None
            if rs == 28:
                v = GP + s16(imm)
            elif rs in lui:
                v = lui[rs] + (imm if op == 13 else s16(imm))
            if v is not None:
                note = f"; {v:08x}"
                if v in strings:
                    note += f' "{strings[v]}"'
                elif base <= v < base + len(buf) - 3 and op == 0x23:
                    note += f" = {struct.unpack_from('<I', buf, v - base)[0]:08x}"
            if op < 0x28:
                lui.pop(rt, None)
        elif op == 0:
            lui.pop(w >> 11 & 31, None)
        ins = next(md.disasm(struct.pack("<I", w), a), None)
        text = f"{ins.mnemonic} {ins.op_str}" if ins else f".word {w:08x}"
        print(f"{'L' if a in targets else ' '}{a:08x} {text.replace('$', '')} {note}".rstrip())


def callers(target):
    word = 0x0C000000 | (target & 0x0FFFFFFF) >> 2
    for stem, rel, base, _, code in TARGETS:
        buf = (TREE / rel).read_bytes()
        hits = [base + o for lo, hi in code for o in range(lo, min(hi, len(buf) - 3), 4)
                if struct.unpack_from("<I", buf, o)[0] == word]
        if hits:
            print(f"{stem}: {len(hits)}: " + " ".join(f"{h:08x}" for h in hits[:40]))


if __name__ == "__main__":
    if sys.argv[1] == "--callers":
        for x in sys.argv[2:]:
            print("==", x)
            callers(int(x, 16))
    else:
        listing(sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3], 16))
