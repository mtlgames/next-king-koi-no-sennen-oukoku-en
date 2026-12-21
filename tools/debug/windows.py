"""Static list of windows and the text drawn into them: every call to the window and text routines with the constant
arguments resolved, in code order, grouped by function.

    python -X utf8 tools/debug/windows.py game > out.txt
    python -X utf8 tools/debug/windows.py --unresolved     # strings whose window the code doesn't show

drawn() gives {string id: {(width, height), ...}}; tools/fit.py builds on it."""
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import callers  # noqa: E402
from extract import TARGETS, TREE  # noqa: E402
from wider import patched  # noqa: E402

CALLS = {
    0x800246EC: ("WIN+frame", 4), 0x800240F8: ("WIN", 4), 0x80028A50: ("DRAW", 2), 0x80028C94: ("PRINTF", 4),
    0x80028CC4: ("VPRINTF", 3), 0x80028CE8: ("PRINTF cur", 3), 0x8002740C: ("CLEAR", 1), 0x80028014: ("PUSHSTR", 1),
    0x80028070: ("PUSHINT", 1), 0x80027380: ("CHOOSE", 3), 0x800272FC: ("CHOOSE", 2), 0x8002735C: ("CHOOSE", 2),
    0x800248E8: ("CLOSE", 1), 0x80027FC0: ("CURSOR", 3), 0x800BF708: ("SAY one of", 4), 0x80036EA0: ("sprintf", 4),
    0x80036D5C: ("strcpy", 2), 0x800AF6D0: ("MENU", 4), 0x800AF78C: ("MENU xywh", 4), 0x800AF4D8: ("WIN+frame", 4),
    0x800BE294: ("SAY", 1), 0x800BE304: ("SAY", 1),
    0x800BE7B8: ("SAY2", 1), 0x800BE54C: ("SPEAK", 3), 0x800BE4E8: ("SPEAK", 3), 0x800BE518: ("SPEAK", 3),
    0x800BE67C: ("itemname", 1), 0x800BE704: ("princename", 1), 0x800BE648: ("title", 1), 0x800BE620: ("place", 1),
    0x800BE77C: ("skillname", 1), 0x800BE740: ("princename2", 1),
    0x800C3CE8: ("WIN cells", 2), 0x800C3D30: ("CLOSE", 0),
}
# routines inside one overlay
LOCAL = {"gmain": {0x800FA160: ("SAY one of", 4), 0x800E823C: ("SAY one of", 3)}, "btl": {0x800F895C: ("WARN", 1)}}
DIALOGUE = (240, 48)
STACK_ARGS = ("SAY one of", "sprintf", "PRINTF", "MENU", "MENU xywh")


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def routines(stem):
    """The call table for one binary: TITLE and GOPEN replace GAME.BIN, so its addresses mean nothing there."""
    game = stem not in ("slps", "title", "gopen")
    return {a: c for a, c in CALLS.items() if game or not 0x800A0000 <= a < 0x800CA000} | LOCAL.get(stem, {})


class Window(tuple):
    """(x, y, w, h); unknown parts are None"""


def calls(stem):
    """Yields (function, address, name, arguments): numbers, Windows, or None."""
    _, rel, base, _, code = next(t for t in TARGETS if t[0] == stem)
    buf = patched(rel, (TREE / rel).read_bytes(), base)
    memory, known = {}, routines(stem)
    for lo, hi in code:
        reg, stack, pending, func = {0: 0}, {}, None, lo + base
        for o in range(lo, min(hi, len(buf) - 3), 4):
            w = struct.unpack_from("<I", buf, o)[0]
            op, rs, rt, rd, imm = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w & 0xFFFF
            a = base + o
            left = reg.get(rs)
            if op == 9 and rs == rt == 29 and imm & 0x8000:
                func, reg, stack = a, {0: 0}, {}
            elif op == 0x0F:
                reg[rt] = imm << 16
            elif op in (8, 9):
                reg[rt] = ("sp", imm) if rs == 29 else left + s16(imm) & 0xFFFFFFFF if isinstance(left, int) else None
            elif op == 13:
                reg[rt] = left | imm if isinstance(left, int) else None
            elif op == 0 and w & 0x3F in (0x21, 0x25):
                x, y = left, reg.get(rt)
                reg[rd] = x if rt == 0 else y if rs == 0 else x + y if isinstance(x, int) and isinstance(y, int) \
                    else None
            elif op == 0x23:
                reg[rt] = stack.get(imm) if rs == 29 else memory.get(left + s16(imm)) if isinstance(left, int) else None
            elif op in (0x29, 0x2B):
                if rs == 29:
                    stack[imm] = reg.get(rt)
                elif isinstance(left, int) and op == 0x2B:
                    memory[left + s16(imm)] = reg.get(rt)
            elif op == 0 and w & 0x3F not in (8, 9, 0x18, 0x19, 0x1A, 0x1B, 0x11, 0x13):
                reg[rd] = None
            elif op in (10, 11, 12, 14) or 0x20 <= op < 0x28:
                reg[rt] = None
            reg[0] = 0
            if pending is not None:
                name, n = known.get(pending[1], (None, 4))
                args = [reg.get(4 + i) for i in range(n)]
                if name in STACK_ARGS:
                    args += [stack.get(k) for k in range(0x10, 0x28, 4)]
                if name == "MENU":  # a0 -> four halfwords, in the data or on the stack
                    p = args[0]
                    if isinstance(p, int) and 0 <= p - base < len(buf) - 8:
                        args[0] = Window(struct.unpack_from("<4H", buf, p - base))
                    elif isinstance(p, tuple) and p[0] == "sp":
                        args[0] = Window(stack.get(p[1] + 2 * i) for i in range(4))
                if name == "WIN cells":
                    args = [None, None, args[0] * 12 + 4 & 0xFFFC, args[1] * 16] if None not in args else [None] * 4
                if name:
                    yield func, pending[0], name, args
                for r in (1, 2, 3, *range(4, 16), 24, 25):
                    reg[r] = None
                reg[2] = Window(args) if name and name.startswith("WIN") else None
                pending = None
            if op == 3:
                pending = (a, (w & 0x3FFFFFF) << 2 | 0x80000000)


def strings(stem):
    out = {}
    for f in dict.fromkeys(("slps", "game", stem)):
        for e in json.loads((ROOT / f"script/{f}.json").read_text(encoding="utf-8")):
            if e["status"] != "data":
                out[int(e["addr"], 16)] = e
    return out


def sized(win):
    return isinstance(win, Window) and all(isinstance(v, int) for v in win[2:4]) and tuple(win[2:4])


def drawn(stem):
    """{string id: {(w, h) or None}} for the strings handed to a text routine; None = window not shown by the code.
    SAY, SPEAK and PRINTF cur draw into the window opened last (0x800670b8), else the dialogue window."""
    text, out = strings(stem), {}

    def add(v, size):
        if isinstance(v, int) and v in text:
            out.setdefault(text[v]["id"], set()).add(size or None)

    func, opened = None, []
    for f, at, name, args in calls(stem):
        if f != func:
            func, opened = f, []
        current = (sized(opened[-1]) or None) if opened else DIALOGUE
        if name.startswith("WIN"):
            opened.append(Window(args))
        elif name == "WARN":
            add(args[0], (240, 64))
        elif name == "CLOSE" and opened:
            opened.pop()
        elif name in ("SAY", "SPEAK", "SAY one of", "PRINTF cur"):
            for v in args:
                add(v, current)
        elif name == "SAY2":
            add(args[0], (180, 48))
        elif name in ("DRAW", "PRINTF", "VPRINTF"):
            add(args[1], sized(args[0]))
        elif name == "MENU":
            add(args[2], sized(args[0]))
        elif name == "MENU xywh":
            add(args[4], sized(Window(args[:4])))
    # branches the linear walk loses: the callee alone still tells speech
    known = routines(stem)
    for sid, reached in callers.all_calls(stem).items():
        names = {known.get(c, ("",))[0] for c, _ in reached}
        if sid not in out and names & {"SAY", "SPEAK", "SAY one of", "WARN"}:
            out[sid] = {(240, 64) if "WARN" in names else DIALOGUE}
    return out


def listing(stem, talk):
    text = strings(stem)

    def show(v):
        if isinstance(v, Window):
            return "WIN" + str(tuple(v))
        if isinstance(v, int) and v in text and v > 0x80010000:
            return f'{text[v]["id"]} "{text[v]["jp"][:60]}"'
        return "?" if v is None else hex(v) if isinstance(v, int) and v > 0xFFFF else str(v)

    for func, at, name, args in calls(stem):
        if talk or name not in ("SAY", "SPEAK", "SAY one of"):
            while args and args[-1] is None:
                args.pop()
            print(f"{func:08x} {at:08x} {name}({', '.join(map(show, args))})")


if __name__ == "__main__":
    if sys.argv[1] == "--unresolved":
        for t in TARGETS:
            known = drawn(t[0])
            for e in json.loads((ROOT / f"script/{t[0]}.json").read_text(encoding="utf-8")):
                if e["status"] != "data" and not any(known.get(e["id"], ())):
                    print(e["id"], e["jp"][:60])
    else:
        listing(sys.argv[1], "--talk" in sys.argv)
