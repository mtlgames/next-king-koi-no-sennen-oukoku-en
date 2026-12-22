"""Graphics text: read and write the image chunks of the disc's .BIN archives (docs/re/disc.md, sections 2-3).

    python -X utf8 tools/gfx.py dump DATA/DATATTL.BIN 6     # original chunk -> work/gfx/jp/DATATTL_6.png
    python -X utf8 tools/gfx.py dump DATA/DATATTL.BIN       # every image chunk of the archive
    python -X utf8 tools/gfx.py check                       # re-import every redrawn PNG, report sizes
    python -X utf8 tools/gfx.py selftest

A redraw is gfx/out/<ARCHIVE>_<chunk>.png, RGBA, same size as the dump. Pixels equal to the dump keep their palette
index; the others take the nearest colour of the original palette. The build picks up every PNG in gfx/out/."""
import hashlib
import os
import struct
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work/tree"
OUT = ROOT / "gfx/out"
JP = ROOT / "work/gfx/jp"
CACHE = ROOT / "work/gfx/lzss"


def split(data):
    """-> (id base, chunks)"""
    head = struct.unpack_from("<I", data)[0]
    n = head & 0xFFFF
    offs = [*struct.unpack_from(f"<{n}I", data, 4), len(data)]
    assert offs[0] == (n + 1) * 4, "not an archive"
    return head >> 16, [data[a:b] for a, b in zip(offs, offs[1:])]


def join(base, chunks):
    out, off = [struct.pack("<I", base << 16 | len(chunks))], (len(chunks) + 1) * 4
    for c in chunks:
        assert len(c) % 4 == 0
        out.append(struct.pack("<I", off))
        off += len(c)
    return b"".join(out + chunks)


def unlzss(src, pos):
    """One block -> (bytes, position after it)"""
    out, bits, left = bytearray(), 0, 0

    def bit():
        nonlocal bits, left, pos
        if not left:
            bits, left, pos = src[pos], 8, pos + 1
        b = bits & 1
        bits >>= 1
        left -= 1
        return b

    while True:
        if bit():
            out.append(src[pos])
            pos += 1
            continue
        if bit():
            v = src[pos]
            pos += 1
            n, disp = (v >> 6) + 2, (v & 0x3F) - 64
        else:
            v = src[pos] << 8 | src[pos + 1]
            pos += 2
            n, disp = v >> 12, (v & 0xFFF) - 4096
            if n:
                n += 2
            else:
                b = src[pos]
                pos += 1
                if not b:
                    return bytes(out), pos
                n = b + 2
        for _ in range(n):
            out.append(out[disp])


def matches(data):
    """For each position the longest match in the 64-byte and in the 4096-byte window: (len, dist) pairs."""
    chains, res = {}, []
    n = len(data)
    for i in range(n):
        near = far = (0, 0)
        key = data[i:i + 2]
        chain = chains.setdefault(key, [])
        for tries, j in enumerate(reversed(chain)):
            d = i - j
            if d > 4096 or tries > 128:  # shortcut: 128 candidates, raise it if a redraw must shrink further
                break
            k, top = 2, min(257, n - i)
            while k < top and data[j + k] == data[i + k]:
                k += 1
            if len(key) == 2:
                if d <= 64 and k > near[0]:
                    near = (min(k, 5), d)
                if k > far[0]:
                    far = (k, d)
            if far[0] == top:
                break
        chain.append(i)
        res.append((near, far))
    return res


def lzss(data):
    """Compress one block, choosing the cheapest parse for the matches found."""
    n, found = len(data), matches(data)
    cost, pick = [0] * (n + 1), [None] * n
    for i in range(n - 1, -1, -1):
        cost[i], pick[i] = cost[i + 1] + 9, None
        (a, da), (b, db) = found[i]
        for k in range(2, a + 1):
            if cost[i + k] + 10 < cost[i]:
                cost[i], pick[i] = cost[i + k] + 10, (k, da)
        for k in {b, min(b, 17), *range(3, min(b, 17) + 1)}:
            if k >= 3 and cost[i + k] + (18 if k <= 17 else 26) < cost[i]:
                cost[i], pick[i] = cost[i + k] + (18 if k <= 17 else 26), (k, db)
    out, flag, used = bytearray(), 0, 8

    def bit(b):
        nonlocal flag, used
        if used == 8:
            flag, used = len(out), 0
            out.append(0)
        out[flag] |= b << used
        used += 1

    i = 0
    while i < n:
        if pick[i] is None:
            bit(1)
            out.append(data[i])
            i += 1
            continue
        k, d = pick[i]
        bit(0)
        if k <= 5 and d <= 64 and (k - 2) < 4:
            bit(1)
            out.append((k - 2) << 6 | (64 - d))
        else:
            bit(0)
            v = 4096 - d
            if k <= 17:
                out += bytes(((k - 2) << 4 | v >> 8, v & 0xFF))
            else:
                out += bytes((v >> 8, v & 0xFF, k - 2))
        i += k
    bit(0)
    bit(0)
    return bytes(out + b"\0\0\0")


def block(w):
    return 0x10000 - 0x10000 % (w * 2)


def is_image(c):
    if len(c) < 12:
        return False
    w, h, x, y = struct.unpack_from("<4H", c)
    return 0 < w <= 1024 and 0 < h & 0x3FFF <= 512 and h >> 14 == 1 and x < 1024 and y < 512


def pixels(chunk):
    """-> (halfwords per row, rows, the uncompressed bytes)"""
    w, h = struct.unpack_from("<2H", chunk)
    h &= 0x3FFF
    out, pos = b"", 8
    while len(out) < w * h * 2:
        part, pos = unlzss(chunk, pos)
        out += part
    pad = len(out) - w * h * 2
    assert 0 <= pad <= 1 and 0 <= len(chunk) - pos <= 3, "bad image chunk"
    return w, h, out[:w * h * 2]


def repack(chunk, raw):
    """Compressing takes seconds an image, so the result is kept in work/gfx/lzss/ by content."""
    saved = CACHE / hashlib.sha1(chunk[:8] + raw).hexdigest()
    if saved.is_file():
        return saved.read_bytes()
    size = block(struct.unpack_from("<H", chunk)[0])
    out = chunk[:8] + b"".join(lzss(raw[i:i + size]) for i in range(0, len(raw), size))
    out += bytes(-len(out) % 4)
    assert pixels(out)[2] == raw
    CACHE.mkdir(parents=True, exist_ok=True)
    part = saved.with_suffix(f".{os.getpid()}")  # another process may be writing the same image
    part.write_bytes(out)
    part.replace(saved)
    return out


def palette(chunks, i):
    """The CLUT that goes with image i -> 15-bit colours, or None. A run of images is followed by its CLUTs in order."""
    a = b = i
    while a and is_image(chunks[a - 1]):
        a -= 1
    while b < len(chunks) and is_image(chunks[b]):
        b += 1
    for c in chunks[b + i - a:b + i - a + 1] + chunks[b:b + 1] + chunks[max(a - 1, 0):a]:
        n = int.from_bytes(c[:2], "little")
        if n in (16, 256) and len(c) == n * 2 + 4:
            return struct.unpack_from(f"<{n}H", c, 4)
    return None


def rgba(pal):
    a = np.array(pal, dtype=np.int32)
    col = np.stack([(a >> s & 31) * 255 // 31 for s in (0, 5, 10)] + [np.where(a == 0, 0, 255)], axis=1)
    return col.astype(np.uint8)


def indices(raw, h, colours):
    a = np.frombuffer(raw, np.uint8).reshape(h, -1)
    return a if colours == 256 else np.stack([a & 15, a >> 4], axis=2).reshape(h, -1)


def dump(rel, i):
    """The original image as an RGBA PIL image"""
    chunks = split((TREE / rel).read_bytes())[1]
    pal = palette(chunks, i)
    _, h, raw = pixels(chunks[i])
    return Image.fromarray(rgba(pal)[indices(raw, h, len(pal))])


def redraw(chunks, i, png):
    pal = palette(chunks, i)
    _, h, raw = pixels(chunks[i])
    old, colours = indices(raw, h, len(pal)), rgba(pal).astype(np.int32)
    new = np.asarray(png.convert("RGBA")).astype(np.int32)
    assert new.shape[:2] == old.shape, f"size {new.shape[1::-1]}, want {old.shape[::-1]}"
    new = np.where(new[..., 3:] < 128, 0, new)
    new[..., 3] = np.where(new[..., 3] < 128, 0, 255)
    changed = (new != colours[old]).any(axis=2)
    out = old.copy()
    todo, back = np.unique(new[changed], axis=0, return_inverse=True)
    if len(todo):
        d = ((todo[:, None, :3] - colours[None, :, :3]) ** 2).sum(2) + (todo[:, None, 3] != colours[None, :, 3]) * 10**6
        out[changed] = d.argmin(1)[back.reshape(-1)]
    raw = out.astype(np.uint8) if len(pal) == 256 else (out[:, ::2] | out[:, 1::2] << 4).astype(np.uint8)
    return repack(chunks[i], raw.tobytes())


def archive(stem):
    """DATATTL -> DATA/DATATTL.BIN; a stem in two folders is written BATTLE+DATAIT"""
    folder, _, name = stem.rpartition("+")
    hits = [p for p in TREE.glob(f"{folder or '*'}/{name}.BIN") if p.parent.name != "MOD"]
    if len(hits) > 1:
        hits = [p for p in hits if p.parent.name == "DATA"]
    assert len(hits) == 1, f"{stem}: {hits}"
    return hits[0].relative_to(TREE).as_posix()


def redrawn(png):
    """-> (archive, chunk number, new chunk)"""
    stem, _, i = png.stem.rpartition("_")
    rel = archive(stem)
    return rel, int(i), redraw(split((TREE / rel).read_bytes())[1], int(i), Image.open(png))


def files(base=None):
    """{archive: new bytes} for every PNG in gfx/out. base: files another step has already changed."""
    out = dict(base or {})
    with ThreadPoolExecutor(1) if CACHE.is_dir() else ProcessPoolExecutor(4) as pool:
        for rel, i, chunk in pool.map(redrawn, sorted(OUT.glob("*.png"))):
            head, chunks = split(out.get(rel) or (TREE / rel).read_bytes())
            chunks[i] = chunk
            out[rel] = join(head, chunks)
    return out


def selftest():
    for rel, i in (("DATA/DATATTL.BIN", 6), ("DATA/DATAMAIN.BIN", 9), ("DATA/DATACAL.BIN", 4)):
        data = (TREE / rel).read_bytes()
        head, chunks = split(data)
        assert join(head, chunks) == data
        raw = pixels(chunks[i])[2]
        new = redraw(chunks, i, dump(rel, i))
        assert pixels(new)[2] == raw, rel
        print(rel, i, len(chunks[i]), "->", len(new))
    print("selftest ok")


def main():
    cmd, *a = sys.argv[1:] or ["--help"]
    if cmd == "dump":
        chunks = split((TREE / a[0]).read_bytes())[1]
        JP.mkdir(parents=True, exist_ok=True)
        for i in map(int, a[1:]) if a[1:] else [i for i, c in enumerate(chunks) if is_image(c) and palette(chunks, i)]:
            path = JP / f"{Path(a[0]).stem}_{i}.png"
            dump(a[0], i).save(path)
            print(path.relative_to(ROOT).as_posix(), Image.open(path).size)
    elif cmd == "check":
        for rel, data in files().items():
            print(rel, (TREE / rel).stat().st_size, "->", len(data))
    elif cmd == "selftest":
        selftest()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
