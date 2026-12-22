"""Build build/next-king_en.bin/.cue from the dump in rom/ (checked against rom.sha1 first).

    python -X utf8 tools/build.py                       # the English build
    python -X utf8 tools/build.py --marker              # every string replaced by <offset> filler, in build/marker.*
    python -X utf8 tools/build.py --out NAME --qa ID=text ...   # single strings overridden, in build/NAME.*

The disc is unpacked once into work/tree + work/layout.xml, which stay untouched. Changed files go to
work/build/<name>/ and a copy of the layout points at them."""
import argparse
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import check_rom

ROOT = Path(__file__).resolve().parents[1]
MKPSXISO = ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64"
CUE = "rom/Next King - Koi no Sennen Oukoku (Japan) (Genteiban).cue"
LAYOUT = ROOT / "work/layout.xml"
NAME = "next-king_en"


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


def stage(files, name):
    """Write the changed files and a layout that takes them instead of the originals."""
    tree = ET.parse(LAYOUT)
    root_dir = tree.getroot().find("track/directory_tree")
    for rel, data in files.items():
        path = LAYOUT.parent / "build" / name / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        *dirs, leaf = rel.split("/")
        node = root_dir
        for d in dirs:
            node = next(n for n in node.findall("dir") if n.get("name") == d and len(n))
        next(n for n in node.findall("file") if n.get("name") == leaf).set("source", f"build/{name}/{rel}")
    layout = LAYOUT.parent / f"layout_{name}.xml"
    tree.write(layout, encoding="utf-8", xml_declaration=True)
    return layout


def build(name=NAME, texts=None):
    import insert  # needs the unpacked tree
    import movie
    check_rom.check()
    unpack()
    locs = {}
    files, log = insert.build_files(insert.english() if texts is None else texts, locs)
    files |= movie.files()
    (ROOT / "build").mkdir(exist_ok=True)
    with open(ROOT / f"build/{name}.writes.txt", "w", encoding="utf-8", newline="\n") as f:
        f.writelines(f"{rel}\t{off:X}\t{old.hex()}\t{new.hex()}\t{by}\n" for rel, off, old, new, by in log)
    if name == NAME:
        from extract import TARGETS
        tags = {stem: 0x80 + i for i, (stem, *_) in enumerate(TARGETS)}
        with open(ROOT / "build/strings.tsv", "w", encoding="utf-8", newline="\n") as f:
            for sid, addr in sorted(locs.items()):
                tag = tags[sid.split("_", 1)[0].lower()]
                f.write(f"{sid}\t{(tag << 24) | (addr & 0xFFFFFF):08x}\n")
    out = ROOT / "build" / name
    repack(out.with_suffix(".bin"), out.with_suffix(".cue"), stage(files, name))
    return out.with_suffix(".cue")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--marker", action="store_true")
    ap.add_argument("--line-px", type=int, help="marker lines this wide instead of as wide as the Japanese")
    ap.add_argument("--out", help="build name (default: next-king_en, or marker)")
    ap.add_argument("--qa", action="append", default=[], metavar="ID=TEXT")
    a = ap.parse_args()
    texts = None
    if a.marker or a.qa:
        import insert
        texts = insert.markers(a.line_px) if a.marker else insert.english()
        texts.update(q.split("=", 1) for q in a.qa)
    name = a.out or ("marker" if a.marker else NAME)
    if texts is not None and name == NAME:
        ap.error("--qa needs --out: it must not replace the release build")
    print("built", build(name, texts).relative_to(ROOT).as_posix())


if __name__ == "__main__":
    main()
