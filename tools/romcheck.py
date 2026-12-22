"""Check every write made by insert.build_files() and asm/*.asm via the skill's romdiff.py.

    python -X utf8 tools/romcheck.py          # checks in-memory build against work/tree/
    python -X utf8 tools/romcheck.py --save   # also checks build/next-king_en.writes.txt

Verifies:
- Every logged write matches work/tree/ original bytes (no stale address / wrong revision).
- No two writes overlap.
- No byte outside the write log and asm/vwf.asm + asm/title.asm changed ranges is modified.
- Asm hook ranges are derived by assembling onto all-0x00 and all-0xFF copies of the original."""
import collections
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import insert  # noqa: E402
from extract import TARGETS, TREE  # noqa: E402
from skill import SKILL  # noqa: E402

ROMDIFF = Path(SKILL) / "scripts/romdiff.py"
ASM_PATCHES = {
    insert.EXE: ("asm/vwf.asm", "EXE_IN", "EXE_OUT"),
    insert.TITLE: ("asm/title.asm", "TITLE_IN", "TITLE_OUT"),
}


def asm_ranges(rel, orig):
    """Inclusive byte ranges that the asm patch can touch (diff of assembling onto 0x00 and 0xFF)."""
    asm_path, in_k, out_k = ASM_PATCHES[rel]
    touched = set()
    for fill in (0x00, 0xFF):
        patched = insert.assemble_patch(asm_path, bytes([fill]) * len(orig), in_k, out_k)
        for i, (a, b) in enumerate(zip(bytes([fill]) * len(orig), patched)):
            if a != b:
                touched.add(i)
    # Also include exact bytes where the real original happens to equal both outputs (no-op writes)
    real = insert.assemble_patch(asm_path, orig, in_k, out_k)
    for i, (a, b) in enumerate(zip(orig, real)):
        if a != b:
            touched.add(i)
    ranges = []
    for i in sorted(touched):
        if ranges and i == ranges[-1][1] + 1:
            ranges[-1][1] = i
        else:
            ranges.append([i, i])
    return [f"{lo:X}-{hi:X}" for lo, hi in ranges]


def main():
    files, log = insert.build_files(insert.english())
    by_file = collections.defaultdict(list)
    for rel, off, old, new, by in log:
        by_file[rel].append((off, old, new, by))

    errors = []
    targets = {t[1] for t in TARGETS}
    with tempfile.TemporaryDirectory() as tmp:
        for rel in sorted(targets):
            orig = (TREE / rel).read_bytes()
            new = files.get(rel, orig)
            writes = by_file.get(rel, [])
            if rel not in ASM_PATCHES and not writes and new == orig:
                continue
            orig_p = Path(tmp, rel.replace("/", "_") + ".orig")
            new_p = Path(tmp, rel.replace("/", "_") + ".new")
            w_p = Path(tmp, rel.replace("/", "_") + ".writes")
            orig_p.write_bytes(orig)
            new_p.write_bytes(new)
            # Filter out writes superseded by an asm patch at the same address? Keep all, pass asm ranges as allowed.
            # romdiff --writes rejects writes whose NEW doesn't match (e.g. if asm overwrote a wider/text byte);
            # drop only bytes strictly inside asm_ranges from the write-log lines.
            extra = asm_ranges(rel, orig) if rel in ASM_PATCHES else []
            asm_set = set()
            for r in extra:
                lo, hi = map(lambda s: int(s, 16), r.split("-"))
                asm_set.update(range(lo, hi + 1))
            lines = []
            for off, old_b, new_b, by in writes:
                if any(off + i in asm_set for i in range(len(new_b))):
                    continue
                old_padded = old_b.ljust(len(new_b), b"\xff")
                lines.append(f"{off:X} {old_padded.hex()} {new_b.hex()} {by}\n")
            # insert.py zero-extends overlays across the BSS margin before appending, and aligns EOF to 4 bytes.
            # Allow only pure-0x00 bytes strictly past len(orig) that are not covered by a write.
            if len(new) > len(orig):
                written = {off + i for off, _, nb, _ in writes for i in range(len(nb))}
                zeros = [i for i in range(len(orig), len(new)) if i not in written and new[i] == 0x00]
                zranges = []
                for i in zeros:
                    if zranges and i == zranges[-1][1] + 1:
                        zranges[-1][1] = i
                    else:
                        zranges.append([i, i])
                extra.extend(f"{lo:X}-{hi:X}" for lo, hi in zranges)
            w_p.write_text("".join(lines), encoding="utf-8", newline="\n")
            cmd = [sys.executable, "-X", "utf8", str(ROMDIFF), str(orig_p), str(new_p), *extra, "--writes", str(w_p)]
            r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
            if r.returncode:
                errors.append(f"{rel}:\n{r.stdout}{r.stderr}")

    if errors:
        print("\n".join(errors))
        return 1
    print(f"romcheck ok: {len(by_file)} binaries, {len(log)} writes, asm ranges verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
