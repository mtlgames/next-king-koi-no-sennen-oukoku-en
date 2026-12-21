"""Which routine each script string is handed to: the basis for the box groups in docs/boxes.tsv.

For every lui/addiu reference, follow the code to the next jal and note the argument register that holds the string.

    python -X utf8 tools/callers.py            # summary: callee, argument, count, sample ids
"""
import collections
import json
import struct
from pathlib import Path

from extract import TARGETS, TREE

ROOT = Path(__file__).resolve().parents[1]
ARGS = {4: "a0", 5: "a1", 6: "a2", 7: "a3"}


def callee(buf, base, lo_off):
    """(callee, argument) reached by the address built at lo_off; (None, reg) if it isn't an argument of a call."""
    reg = struct.unpack_from("<I", buf, lo_off)[0] >> 16 & 31
    o, stop = lo_off + 4, lo_off + 160
    prev = struct.unpack_from("<I", buf, lo_off - 4)[0]
    if prev >> 26 == 3:  # built in the delay slot
        return (prev & 0x3FFFFFF) << 2 | 0x80000000, ARGS.get(reg, "stack")
    stored = None
    while o < min(stop, len(buf) - 7):
        w = struct.unpack_from("<I", buf, o)[0]
        op, rs, rt = w >> 26, w >> 21 & 31, w >> 16 & 31
        if op == 3:
            # the delay slot may still move or store the string
            d = struct.unpack_from("<I", buf, o + 4)[0]
            if d >> 26 == 0 and d & 0x3F == 0x21 and (d >> 21 & 31) == reg and d >> 16 & 31 == 0:
                reg = d >> 11 & 31
            if d >> 26 == 0x2B and d >> 16 & 31 == reg and d >> 21 & 31 == 29:
                stored = "sp+%x" % (d & 0xFFFF)
            return (w & 0x3FFFFFF) << 2 | 0x80000000, stored or ARGS.get(reg, "r%d" % reg)
        if op == 2:  # unconditional jump: follow it
            d = struct.unpack_from("<I", buf, o + 4)[0]
            if d >> 26 == 0 and d & 0x3F == 0x21 and (d >> 21 & 31) == reg and d >> 16 & 31 == 0:
                reg = d >> 11 & 31
            t = ((w & 0x3FFFFFF) << 2 | 0x80000000) - base
            if not 0 <= t < len(buf) - 7:
                return None, "jump"
            o, stop = t, t + 160
            continue
        if op == 0 and w & 0x3F == 0x21 and rs == reg and rt == 0:
            reg = w >> 11 & 31
        elif op == 0x2B and rt == reg and rs == 29:
            stored = "sp+%x" % (w & 0xFFFF)
        o += 4
    return None, ARGS.get(reg, "r%d" % reg)


def all_calls(only=None):
    """{string id: [(callee or None, how), ...]}; word references give ('word', address)."""
    out = {}
    for stem, rel, base, _, _ in TARGETS:
        if only not in (None, stem):
            continue
        buf = (TREE / rel).read_bytes()
        for e in json.loads((ROOT / f"script/{stem}.json").read_text(encoding="utf-8")):
            if e["status"] == "data":
                continue
            got = out.setdefault(e["id"], [])
            for r in e["refs"]:
                if r["type"] == "lui":
                    got.append(callee(buf, base, int(r["lo_off"], 16)))
                elif r["type"] == "word":
                    got.append(("word", r["addr"]))
                else:
                    got.append(("inline", ""))
    return out


if __name__ == "__main__":
    groups = collections.defaultdict(list)
    for sid, calls in all_calls().items():
        for c, how in calls or [("none", "")]:
            key = "%08x" % c if isinstance(c, int) else str(c)
            groups[key, how if key not in ("word", "inline") else sid.split("_")[0]].append(sid)
    for (c, how), ids in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        print(c, how, len(ids), *ids[:4])
