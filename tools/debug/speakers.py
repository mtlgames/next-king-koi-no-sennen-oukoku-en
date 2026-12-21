"""Who really speaks each line: the first argument of the game's SPEAK calls, checked against script/speakers.tsv.

    python -X utf8 tools/debug/speakers.py             # lines whose speakers.tsv row names someone else; exit 1 if any
    python -X utf8 tools/debug/speakers.py ID...       # the speakers the code gives these lines

SPEAK(speaker, voice clip, text) = 0x800be54c. A line several people share has several speakers: its speakers.tsv row
must name them all ("Caraway / Anise"). Lines drawn without SPEAK (SAY, tables) are not covered."""
import collections
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from extract import TARGETS, TREE  # noqa: E402

SPEAK = {0x800BE54C, 0x800BE4E8, 0x800BE518}
NAMES = {0: "Chamomile", 1: "Caraway", 2: "Coriander", 3: "Anise", 4: "Dill", 5: "Fennel", 6: "Myeline", 7: "Saffron",
         8: "Cumin", 9: "Rosemary", 10: "Ginger", 11: "Chicory", 12: "Angelica", 18: "King Henry", 23: "Mignonette"}


def written(w):
    """The register an instruction writes, or None."""
    op, rt, rd = w >> 26, w >> 16 & 31, w >> 11 & 31
    if op == 0:
        return None if w & 63 in (8, 0x18, 0x19, 0x1A, 0x1B) else rd
    return rt if 8 <= op <= 15 or 32 <= op <= 38 else None


def calls(buf, base, lo, hi):
    """(call address, speaker or None, text address or None) of every path into every SPEAK call."""
    words = struct.unpack_from(f"<{(hi - lo) // 4}I", buf, lo)
    start, before = base + lo, collections.defaultdict(list)  # before[a] = instructions that can run just before a
    for i, w in enumerate(words):
        at, op = start + 4 * i, w >> 26
        prev = words[i - 1] if i else 0
        jumps = prev >> 26 == 2 or prev >> 26 == 0 and prev & 63 == 8 or prev >> 16 == 0x1000  # j, jr, b
        if not jumps:
            before[at + 4].append(at)
        target = None
        if op == 2:
            target = at + 4 & 0xF0000000 | (w & 0x3FFFFFF) << 2
        elif op in (1, 4, 5, 6, 7):
            target = at + 4 + 4 * struct.unpack("<h", struct.pack("<H", w & 0xFFFF))[0]
        if target is not None:
            before[target].append(at + 4)  # through the delay slot
    word = {start + 4 * i: w for i, w in enumerate(words)}

    def walk(at, regs, depth):
        """Follow the code backwards until a0 and a2 are known: yields {4: value, 6: value}."""
        w = word.get(at, 0)
        after_call = word.get(at - 8, 0) >> 26 == 3  # the call before (and its delay slot) clobbers both
        reg = written(w)
        if reg in (4, 6) and (reg not in regs or isinstance(regs[reg], tuple)):
            op, rs, imm = w >> 26, w >> 21 & 31, w & 0xFFFF
            low = regs[reg][0] if reg in regs else 0
            regs = dict(regs)
            if op == 15:
                regs[reg] = (imm << 16) + low & 0xFFFFFFFF
            elif op in (9, 13) and rs == 0:
                regs[reg] = imm
            elif op == 9 and rs == reg:
                regs[reg] = ((imm ^ 0x8000) - 0x8000,)  # low half: the lui is still to come
            elif op == 0 and w & 63 in (0x21, 0x25) and not rs and not w >> 16 & 31:
                regs[reg] = 0
            else:
                regs[reg] = None  # computed
        if all(r in regs and not isinstance(regs[r], tuple) for r in (4, 6)) or depth == 60 or after_call:
            yield regs
            return
        for p in before.get(at, ()):
            yield from walk(p, regs, depth + 1)

    for at, w in word.items():
        if w >> 26 == 3 and (0x80000000 | (w & 0x3FFFFFF) << 2) in SPEAK:
            for regs in walk(at + 4, {}, 0):
                yield at, *(None if isinstance(regs.get(r), tuple) else regs.get(r) for r in (4, 6))


def spoken():
    """({id: {speaker number, ...}}, calls whose text or speaker isn't a constant)"""
    out, open_calls = collections.defaultdict(set), []
    for stem, rel, base, _, code in TARGETS:
        if stem == "slps":
            continue
        buf = (TREE / rel).read_bytes()
        ids = {int(e["addr"], 16): e["id"]
               for e in json.loads((ROOT / f"script/{stem}.json").read_text(encoding="utf-8"))}
        for lo, hi in code:
            for at, who, text in calls(buf, base, lo, hi):
                if who is None or text not in ids:
                    open_calls.append(f"{stem} {at:#x}")
                else:
                    out[ids[text]].add(who)
    return out, sorted(set(open_calls))


def main(ids):
    sys.path.append(str(ROOT / "tools"))
    import batches
    said, open_calls = spoken()
    bad = 0
    for sid in sorted(said):
        if ids and sid not in ids:
            continue
        real = [NAMES.get(n, f"#{n:#x}") for n in sorted(said[sid])]
        listed = batches.speaker(sid)
        who = listed.split(" (")[0].split(" / ")
        wrong = any(n in NAMES and NAMES[n] not in who for n in said[sid])
        bad += wrong
        if ids or wrong:
            print(f"{sid}\t{' / '.join(real)}\t{listed}")
    print(f"{len(said)} spoken lines, {bad} with another speaker in speakers.tsv; {len(open_calls)} calls not constant",
          *open_calls[:0 if ids else 10], file=sys.stderr)
    return 1 if bad and not ids else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
