"""Measure every text box in the game: a window of each size, filled to the exact pixel limit tools/fit.py works with.

    python -X utf8 tools/debug/boxshots.py            # sizes without a shot in docs/boxes/; rewrites docs/boxes.tsv
    python -X utf8 tools/debug/boxshots.py WxH ...    # these again (about 8 s each, four at a time)

Every row of a shot must end inside the window with no letter pushed to the next row. The rows' x is the real
one where the code shows it; names in tables are drawn in a box of their own width."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import en  # noqa: E402
import fit  # noqa: E402

WORDS = ("The quick brown fox jumps over the lazy dog while five boxing wizards pack my box with liquor jugs. " * 4)


def row(start, px):
    """Text of exactly px pixels (or the closest under it)."""
    text = ""
    for ch in WORDS[start:]:
        if en.width(text + ch) > px:
            break
        text += ch
    best = {en.width(text): text}
    for cut in range(1, 4):  # swap the tail for narrow letters until the width is exact
        for a in "", "i", "M", "a", "r", "W":
            for b in "", "l", "m", "t", "s":
                t = text[:-cut] + a + b
                best.setdefault(en.width(t), t)
    return best[max(w for w in best if w <= px)]


def shoot(size):
    w, h = map(int, size.split("x"))
    rows = [row(4 * i, w) for i in range(max(h // 16, 1))]
    print(size, [en.width(r) for r in rows], flush=True)
    text = "{delay:00}" + "{nl}".join(rows)
    x, y = (320 - w) // 2 & ~3, (240 - max(h, 16)) // 2
    out = ROOT / "work/qa/boxes" / size
    r = subprocess.run(
        [sys.executable, "-X", "utf8", ROOT / "tools/sk.py", "emu.py", ROOT / "build/next-king_en.cue", "--out", out,
         "--script", ROOT / "tools/debug/warp.lua", "--script", ROOT / "tools/debug/boxshot.lua",
         "--var", "SCENE='test2'", "--var", f"BOX={{{x},{y},{w},{max(h, 16)}}}",
         "--var", f"TEXT='{en.encode(text, False).hex()}'", "--debugger", "--frames", "1100"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log = out / "log.txt"
    if r.returncode or not log.is_file() or "BOX_DRAWN" not in log.read_text(encoding="utf-8", errors="replace"):
        return f"{size}: exit {r.returncode} {r.stdout[-300:]} {r.stderr[-300:]}"
    (ROOT / "docs/boxes" / f"{size}.png").write_bytes((out / "final.png").read_bytes())
    return None


def main(only):
    groups = {}
    for found in fit.boxes().values():
        for b in found:
            old = groups.get(b.group)
            groups[b.group] = b if old is None else old._replace(rows=max(old.rows, b.rows), px=max(old.px, b.px))
    size = {g: f"{min(b.px, 304) + 3 & ~3}x{b.rows * 16}" for g, b in groups.items()}
    (ROOT / "docs/boxes").mkdir(exist_ok=True)
    todo = sorted(set(only) or {s for s in size.values() if not (ROOT / f"docs/boxes/{s}.png").is_file()})
    with ThreadPoolExecutor(4) as pool:
        bad = [e for e in pool.map(shoot, todo) if e]
    with open(ROOT / "docs/boxes.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# group\twrap\tline_max\tshot\tnote   (written by tools/debug/boxshots.py; pixel lint: tools/fit.py)\n")
        for g, b in sorted(groups.items()):
            f.write(f"{g}\tpx\t{b.px}\tdocs/boxes/{size[g]}.png\t{b.rows} rows\n")
    print("\n".join(bad))
    print(f"{len(todo)} sizes, {len(bad)} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
