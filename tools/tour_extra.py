"""Targeted Phase 8 cold-boot flow routes beyond warps (name entry, backspace/random, Versus Mode,
Before You Play, opening movie OP.STR, and New Game -> live board HUD + in-game save fixture).

    python -X utf8 tools/tour_extra.py --jobs 4
"""
import argparse
import sys
from pathlib import Path

from PIL import Image
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
import pool  # noqa: E402

EMU = Path(SKILL) / "scripts/emu.py"
EN_ROM = ROOT / "build/next-king_en.cue"
WARP = ROOT / "tools/debug/warp.lua"
OUT = ROOT / "work/qa/extra"


def make_sheet(paths, out: Path, cols=2):
    ims = [Image.open(p).convert("RGB") for p in paths if Path(p).is_file()]
    if not ims:
        return
    cols = min(cols, len(ims))
    rows = (len(ims) + cols - 1) // cols
    tw, th = max(i.width for i in ims), max(i.height for i in ims)
    c = Image.new("RGB", (cols * tw, rows * th), (16, 16, 16))
    for i, im in enumerate(ims):
        r, k = divmod(i, cols)
        c.paste(im, (k * tw, r * th))
    out.parent.mkdir(parents=True, exist_ok=True)
    c.save(out)


def pick_distinct(rdir: Path, limit=4):
    frames = sorted(p for p in rdir.glob("f*.png") if p.stem[1:].isdigit())
    good, thumbs = [], []
    for p in frames:
        im = Image.open(p).convert("RGB")
        a = np.asarray(im)
        if a.mean() < 4.0 and a.max() < 32:
            continue
        th = np.asarray(im.resize((40, 30)), dtype=np.int16)
        if thumbs and min(np.abs(th - t).mean() for t in thumbs) < 3.0:
            continue
        good.append(p)
        thumbs.append(th)
    if not good and (rdir / "final.png").is_file():
        return [rdir / "final.png"]
    if len(good) <= limit:
        return good
    idxs = [round(i * (len(good) - 1) / (limit - 1)) for i in range(limit)]
    return [good[i] for i in dict.fromkeys(idxs)]


def run_job(name, args, sheet_limit=4):
    rdir = OUT / "_runs" / name
    rdir.mkdir(parents=True, exist_ok=True)
    for old in rdir.glob("f*.png"):
        old.unlink()
    cmd = [sys.executable, "-X", "utf8", str(EMU), str(EN_ROM), "--out", str(rdir), *args]
    rc = pool.run_cmd(cmd, rdir / "emu.log", 240)
    if rc != 0:
        print(f"  [FAIL {rc}] {name}", flush=True)
        return rc
    picked = pick_distinct(rdir, sheet_limit)
    if picked:
        make_sheet(picked, OUT / f"{name}.png")
    print(f"  [ok] {name}: {len(picked)} tiles", flush=True)
    return 0


JOBS = {
    # Opening movie (no skip): prologue (f~200-900), voice credits, profile tagline cards
    "op_movie": [
        "--frames", "4200",
        "--shots", "350,600,900,1550,2350,3100,3600,4000",
    ],
    # Versus Mode: warp to title -> up, right, circle -> step through colour/duration screens
    "versus_mode": [
        "--script", str(WARP), "--var", "SCENE='title'",
        "--route-str", "1500 -;12 up;30 -;12 right;30 -;12 circle;200 -;12 circle;200 -;12 circle;200 -;12 circle;200 -;12 right;30 -;12 circle;200 -;12 circle;200 -",
        "--shots", "1620,1800,2000,2200,2400,2600,2800",
    ],
    # Before You Play: warp to title -> right, circle -> advance through tutorial/master card
    "before_play": [
        "--script", str(WARP), "--var", "SCENE='title'",
        "--route-str", "1500 -;12 right;30 -;12 circle;260 -;12 circle;260 -;12 circle;260 -;12 circle;260 -;12 circle;260 -",
        "--shots", "1620,1850,2100,2350,2600,2850",
    ],
    # Name entry: type A, B, C, move to '<' (row 5 col 13), backspace twice, then press '^' (col 14) for confirm
    "name_backspace": [
        "--script", str(WARP), "--var", "SCENE='title'",
        "--route-str", (
            "1500 -;12 up;30 -;12 circle;260 -;12 circle;260 -;12 circle;260 -;12 circle;150 -;"
            "12 circle;60 -;12 right;25 -;12 circle;60 -;12 right;25 -;12 circle;60 -;"
            "12 up;25 -;12 left;25 -;12 left;25 -;12 circle;60 -;12 circle;60 -;"
            "12 right;25 -;12 circle;220 -;12 circle;220 -;12 circle;220 -;12 circle;220 -"
        ),
        "--shots", "2550,2800,3050,3200,3350,3600,3850,4100",
    ],
    # Name entry random: press '^' immediately (empty name -> random name & suffix)
    "name_random": [
        "--script", str(WARP), "--var", "SCENE='title'",
        "--route-str", (
            "1500 -;12 up;30 -;12 circle;260 -;12 circle;260 -;12 circle;260 -;12 circle;150 -;"
            "12 up;25 -;12 left;25 -;12 circle;200 -;"
            "12 circle;200 -;12 circle;200 -;12 circle;200 -;12 circle;200 -"
        ),
        "--shots", "2550,2850,3050,3250,3450,3650",
    ],
    # New Game -> board HUD (try to reach calendar/hud/loading banner)
    "newgame_hud": [
        "--script", str(WARP), "--var", "SCENE='title'",
        "--route-str", (
            "1500 -;12 up;30 -;12 circle;260 -;12 circle;260 -;12 circle;260 -;12 circle;150 -;"
            "12 up;25 -;12 left;25 -;12 circle;200 -;"
            "12 circle;200 -;12 circle;200 -;12 circle;200 -;12 circle;200 -;"
            "12 circle;200 -;12 circle;200 -;12 circle;200 -;12 circle;200 -;"
            "12 circle;200 -;12 circle;200 -;12 circle;200 -;12 circle;200 -"
        ),
        "--shots", "2600,3400,4000,4400,4800,5200,5600",
    ],
}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    chosen = a.names or list(JOBS)
    print(f"tour_extra: {len(chosen)} runs -> {OUT.relative_to(ROOT)}", flush=True)
    res = pool.run_pool(chosen, lambda n: run_job(n, JOBS[n]), workers=a.jobs)
    bad = [n for n, st in res.items() if st.startswith("FAIL")]
    if bad:
        print("FAILED:", bad)
        return 1
    print("tour_extra ok:", chosen)
    return 0


if __name__ == "__main__":
    sys.exit(main())
