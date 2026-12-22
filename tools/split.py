"""Cut the built single .bin back into the original's three tracks: build/split/ (names and cue as the dump).

    python -X utf8 tools/split.py [--smoke]

Fails when the audio tracks in the build differ from the original: the release patches track 1 only.
--smoke also boots the split set.
"""
import argparse
import filecmp
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "Next King - Koi no Sennen Oukoku (Japan) (Genteiban)"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    out, rom = ROOT / "build/split", ROOT / "rom"
    out.mkdir(parents=True, exist_ok=True)
    audio = [rom / f"{NAME} (Track {n}).bin" for n in (2, 3)]
    built = ROOT / "build/next-king_en.bin"
    left = built.stat().st_size - sum(p.stat().st_size for p in audio)
    with open(built, "rb") as f:
        with open(out / f"{NAME} (Track 1).bin", "wb") as t:
            n = left
            while n:
                chunk = f.read(min(n, 1 << 24))
                t.write(chunk)
                n -= len(chunk)
        for p in audio:
            if f.read(p.stat().st_size) != p.read_bytes():
                sys.exit(f"split: {p.name} differs in the build")
            shutil.copy(p, out / p.name)
    shutil.copy(rom / f"{NAME}.cue", out / f"{NAME}.cue")
    assert not filecmp.cmp(out / f"{NAME} (Track 1).bin", rom / f"{NAME} (Track 1).bin", shallow=False)
    if a.smoke:
        sys.exit(subprocess.run(
            [sys.executable, "-X", "utf8", "tools/sk.py", "emu.py", str(out / f"{NAME}.cue"), "--out",
             "work/qa/release-smoke", "--route", "tools/routes/boot.txt", "--smoke"], cwd=ROOT).returncode)


if __name__ == "__main__":
    main()
