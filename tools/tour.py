"""Run the Phase 8 EN and JP QA tours in parallel via the skill's pool.py and emu.py.

    python -X utf8 tools/tour.py                       # EN tour -> work/qa/tour/
    python -X utf8 tools/tour.py --jp                  # JP ref tour -> work/qa/tour_jp/
    python -X utf8 tools/tour.py title gmain yaroh     # only these scenes (scoped re-tour)
    python -X utf8 tools/tour.py --jobs 4

Each scene boots cold with tools/debug/warp.lua, captures frames after the overlay finishes loading,
picks up to 4 distinct non-black frames, and builds a full-res 2x2 contact sheet (<scene>.png).
"""
import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
import pool  # noqa: E402

EMU = Path(SKILL) / "scripts/emu.py"
SHEET = Path(SKILL) / "scripts/sheet.py"
EN_ROM = ROOT / "build/next-king_en.cue"
JP_ROM = ROOT / "rom/Next King - Koi no Sennen Oukoku (Japan) (Genteiban).cue"
WARP = ROOT / "tools/debug/warp.lua"

# (name, frames, mash_every, shot_start, shot_step, mash_key, extra_args)
# Frame budgets give overlays time to load (~1200-1800) and then advance through dialogue/menus.
SCENES = [
    ("title",      2200,  0, 1450, 200, "circle", []),
    ("title_all",  2200,  0, 1450, 200, "circle", []),
    ("gmain",      4200, 90, 1600, 260, "circle", []),
    ("battle",     3400, 90, 1700, 220, "circle", []),
    ("wend_intro", 4200, 90, 1650, 260, "circle", []),
    ("wend_04",    4200, 90, 1650, 260, "circle", []),
    ("wend_12",    4200, 90, 1650, 260, "circle", []),
    ("wend_14",    4200, 90, 1650, 260, "circle", []),
    ("final_05",   4200, 90, 1650, 260, "circle", []),
    ("final_06",   4200, 90, 1650, 260, "circle", []),
    ("wedd_0",     4400, 90, 1700, 270, "circle", []),
    ("wedd_1",     4400, 90, 1700, 270, "circle", []),
    ("wedd_6",     4400, 90, 1700, 270, "circle", []),
    ("yaroh",      3600, 90, 1600, 220, "circle", []),
    ("world",      3000, 90, 1250, 200, "circle", []),
    ("test2",      2600,  0, 1400, 300, "circle", []),
    ("d_yosei",    3600, 90, 1600, 220, "circle", []),
    ("d_tenku",    3600, 90, 1600, 220, "circle", []),
    ("d_kozan",    2200,  0, 1400, 200, "circle", []),
    ("d_major",    2200,  0, 1400, 200, "circle", []),
    ("d_anisu",    3600, 90, 1600, 220, "circle", []),
    ("d_hokora",   3600, 90, 1600, 220, "circle", []),
    ("d_nigyo",    3600, 90, 1600, 220, "circle", []),
    ("d_stebi",    3600, 90, 1600, 220, "circle", []),
    ("d_sedoh",    3600, 90, 1600, 220, "circle", []),
    ("d_nepti",    3600, 90, 1600, 220, "circle", []),
]


def rom_tag(rom: Path) -> str:
    st = rom.with_suffix(".bin").stat() if rom.with_suffix(".bin").is_file() else rom.stat()
    return f"{rom.name}:{st.st_size}:{int(st.st_mtime)}"


def pick_frames(run_dir: Path, limit: int = 4) -> list[Path]:
    """Pick up to `limit` distinct non-black frames, preferring later visually distinct frames."""
    frames = sorted(p for p in run_dir.glob("f*.png") if p.stem[1:].isdigit())
    if not frames:
        final = run_dir / "final.png"
        return [final] if final.is_file() else []
    good = []
    thumbs = []
    for p in frames:
        im = Image.open(p).convert("RGB")
        a = np.asarray(im)
        if a.mean() < 4.0 and a.max() < 32:
            continue  # black / display off
        th = np.asarray(im.resize((40, 30)), dtype=np.int16)
        if thumbs and min(np.abs(th - t).mean() for t in thumbs) < 3.5:
            continue  # nearly identical to a previously picked frame
        good.append(p)
        thumbs.append(th)
    if not good:
        good = [frames[-1]]
    if len(good) <= limit:
        return good
    # Spread across the distinct captures (always include first and last).
    idxs = [round(i * (len(good) - 1) / (limit - 1)) for i in range(limit)]
    return [good[i] for i in dict.fromkeys(idxs)]


def make_sheet(paths: list[Path], out: Path) -> None:
    ims = [Image.open(p).convert("RGB") for p in paths]
    if not ims:
        return
    cols = 1 if len(ims) == 1 else 2
    rows = (len(ims) + cols - 1) // cols
    tw = max(im.width for im in ims)
    th = max(im.height for im in ims)
    canvas = Image.new("RGB", (cols * tw, rows * th), (16, 16, 16))
    for i, im in enumerate(ims):
        r, c = divmod(i, cols)
        canvas.paste(im, (c * tw + (tw - im.width) // 2, r * th + (th - im.height) // 2))
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)


# Scenes where we also save a zoomed 2x text-box/name-plate crop (<scene>_box.png) for crisp letter-by-letter VQA.
DIALOGUE_SCENES = {
    "gmain", "wend_intro", "wend_04", "wend_12", "wend_14",
    "final_05", "final_06", "world", "d_kozan", "d_major",
    "wedd_0", "wedd_1", "wedd_6",
}


def make_box_crop(paths: list[Path], out: Path) -> None:
    """Stack up to 4 bottom dialogue+nameplate crops (y=138..240) zoomed 2x (640 px wide)."""
    crops = []
    for p in paths:
        im = Image.open(p).convert("RGB")
        # Keep the nameplate (y~144) through bottom border (y~239); scale proportionally if 640x480.
        y0 = int(im.height * 138 / 240)
        c = im.crop((0, y0, im.width, im.height))
        if c.width < 640:
            c = c.resize((c.width * 2, c.height * 2), Image.NEAREST)
        crops.append(c)
    if not crops:
        return
    h = sum(c.height for c in crops)
    w = max(c.width for c in crops)
    canvas = Image.new("RGB", (w, h), (16, 16, 16))
    y = 0
    for c in crops:
        canvas.paste(c, (0, y))
        y += c.height
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)


def run_scene(spec, rom: Path, out_dir: Path, run_root: Path, is_jp: bool = False):
    name, frames, mash, start, step, key, extra = spec
    shots = ",".join(str(f) for f in range(start, frames + 1, step))
    rdir = run_root / name
    rdir.mkdir(parents=True, exist_ok=True)
    # Remove old frames so a re-run never mixes stale shots.
    for old in rdir.glob("f*.png"):
        old.unlink()
    cmd = [
        sys.executable, "-X", "utf8", str(EMU), str(rom),
        "--out", str(rdir),
        "--script", str(WARP),
        "--var", f"SCENE='{name}'",
        "--frames", str(frames),
        "--shots", shots,
    ]
    if not is_jp:
        cmd += ["--var", "FILL_NAMES=1"]
    if mash > 0:
        cmd += ["--mash", str(mash), "--mash-key", key]
    cmd += extra
    r = pool.run_cmd(cmd, rdir / "emu.log", 240)
    if r != 0:
        print(f"  [FAIL {r}] {name}", flush=True)
        return r
    picked = pick_frames(rdir, 4)
    if not picked:
        print(f"  [FAIL no-frames] {name}", flush=True)
        return 2
    make_sheet(picked, out_dir / f"{name}.png")
    if name in DIALOGUE_SCENES:
        make_box_crop(picked, out_dir / f"{name}_box.png")
    print(f"  [ok] {name}: {len(picked)} tiles", flush=True)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*", help="subset of scene names")
    ap.add_argument("--jp", action="store_true", help="tour the original Japanese disc into work/qa/tour_jp")
    ap.add_argument("--out", help="override sheet output dir")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--force", action="store_true", help="ignore cached markers")
    a = ap.parse_args(argv)

    rom = JP_ROM if a.jp else EN_ROM
    out_dir = Path(a.out) if a.out else ROOT / ("work/qa/tour_jp" if a.jp else "work/qa/tour")
    run_root = ROOT / ("work/qa/tour_jp_runs" if a.jp else "work/qa/tour_runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    run_root.mkdir(parents=True, exist_ok=True)

    by_name = {s[0]: s for s in SCENES}
    if a.scenes:
        bad = [s for s in a.scenes if s not in by_name]
        if bad:
            sys.exit(f"unknown scenes: {bad}")
        chosen = [by_name[s] for s in a.scenes]
    else:
        chosen = list(SCENES)

    rtag = rom_tag(rom)
    warp_txt = WARP.read_text(encoding="utf-8")
    names = [s[0] for s in chosen]

    def job_key(name):
        return hashlib.sha1(f"{rtag}|{by_name[name]}|{warp_txt}".encode()).hexdigest()[:16]

    def job_marker(name):
        return run_root / name / ".done"

    print(f"tour {'JP' if a.jp else 'EN'}: {len(names)} scenes -> {out_dir.relative_to(ROOT)} (jobs={a.jobs})", flush=True)
    res = pool.run_pool(
        names,
        lambda n: run_scene(by_name[n], rom, out_dir, run_root, a.jp),
        workers=a.jobs,
        key=None if a.force else job_key,
        marker=None if a.force else job_marker,
    )
    bad = [n for n, st in res.items() if st.startswith("FAIL")]
    if bad:
        print("FAILED:", ", ".join(f"{n} ({res[n]})" for n in bad))
        return 1
    skipped = sum(1 for st in res.values() if st == "skipped")
    print(f"tour {'JP' if a.jp else 'EN'} ok: {len(names)} scenes ({skipped} skipped)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
