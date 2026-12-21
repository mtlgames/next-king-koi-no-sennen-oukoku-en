"""Build build/next-king_en.bin/.cue from the dump in rom/ (checked against rom.sha1 first).

The disc is unpacked once into work/tree + work/layout.xml. No edits are applied yet: the output equals the dump."""
import subprocess
import sys
from pathlib import Path

import check_rom

ROOT = Path(__file__).resolve().parents[1]
MKPSXISO = ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64"
CUE = "rom/Next King - Koi no Sennen Oukoku (Japan) (Genteiban).cue"
LAYOUT = ROOT / "work/layout.xml"
OUT = "build/next-king_en"


def run(exe, *args, cwd=ROOT):
    path = MKPSXISO / exe
    if not path.is_file():
        sys.exit(f"missing {path}: python -X utf8 tools/sk.py fetch_emu.py mkpsxiso --version v2.30")
    r = subprocess.run([path, *args], cwd=cwd, capture_output=True, text=True, errors="replace")
    if r.returncode:
        sys.exit(f"{exe} failed ({r.returncode}):\n{r.stdout[-2000:]}{r.stderr[-2000:]}")


def unpack():
    if LAYOUT.is_file():
        return
    LAYOUT.parent.mkdir(exist_ok=True)
    # -x must be relative: dumpsxiso writes it verbatim into layout.xml. The layout is renamed into place
    # last, so an interrupted unpack is redone.
    run("dumpsxiso.exe", "-x", "tree", "-s", "layout.tmp.xml", "../" + CUE, cwd=LAYOUT.parent)
    (LAYOUT.parent / "layout.tmp.xml").replace(LAYOUT)


def repack(out_bin, out_cue, layout=LAYOUT):
    Path(out_bin).parent.mkdir(parents=True, exist_ok=True)
    run("mkpsxiso.exe", "-y", "-q", "-o", str(out_bin), "-c", str(out_cue), str(layout))


def build():
    check_rom.check()
    unpack()
    repack(ROOT / (OUT + ".bin"), ROOT / (OUT + ".cue"))


if __name__ == "__main__":
    build()
    print(f"built {OUT}.cue")
