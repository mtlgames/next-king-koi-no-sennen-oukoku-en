"""Phase 3 identity build test: unmodified unpack + repack matches every track in rom.sha1."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build
import check_rom

SECTOR = 2352
PREGAP_SECTORS = 150
CHUNK = 1 << 20


def read_rom_sha1():
    entries = []
    for line in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        sha1, name = line.split(None, 1)
        entries.append((sha1.lower(), ROOT / name.strip().lstrip("*")))
    return entries


def sha1_slice(stream, offset, length):
    stream.seek(offset)
    h = hashlib.sha1()
    remaining = length
    while remaining > 0:
        data = stream.read(min(CHUNK, remaining))
        if not data:
            break
        h.update(data)
        remaining -= len(data)
    return h.hexdigest()


def to_msf(sectors):
    minutes, rem = divmod(sectors, 60 * 75)
    seconds, frames = divmod(rem, 75)
    return f"{minutes:02d}:{seconds:02d}:{frames:02d}"


class TestIdentityBuild(unittest.TestCase):
    def test_repack_matches_all_tracks_byte_for_byte(self):
        check_rom.check()
        build.unpack()

        tracks = read_rom_sha1()
        self.assertEqual(len(tracks), 3)
        sizes = [path.stat().st_size for _, path in tracks]
        for path, size in zip((p for _, p in tracks), sizes):
            self.assertEqual(size % SECTOR, 0, f"{path.name} is not a multiple of {SECTOR} bytes")

        with tempfile.TemporaryDirectory() as tmp:
            out_bin = Path(tmp) / "identity.bin"
            out_cue = Path(tmp) / "identity.cue"
            build.repack(out_bin, out_cue)

            self.assertEqual(out_bin.stat().st_size, sum(sizes))
            with open(out_bin, "rb") as f:
                offset = 0
                for (expected_sha1, path), size in zip(tracks, sizes):
                    got = sha1_slice(f, offset, size)
                    self.assertEqual(got, expected_sha1, f"{path.name} mismatch")
                    offset += size

            t1_sec = sizes[0] // SECTOR
            t2_sec = sizes[1] // SECTOR
            expected_cue = (
                'FILE "identity.bin" BINARY\n'
                '  TRACK 01 MODE2/2352\n'
                '    INDEX 01 00:00:00\n'
                '  TRACK 02 AUDIO\n'
                f'    INDEX 00 {to_msf(t1_sec)}\n'
                f'    INDEX 01 {to_msf(t1_sec + PREGAP_SECTORS)}\n'
                '  TRACK 03 AUDIO\n'
                f'    INDEX 00 {to_msf(t1_sec + t2_sec)}\n'
                f'    INDEX 01 {to_msf(t1_sec + t2_sec + PREGAP_SECTORS)}\n'
            )
            self.assertEqual(out_cue.read_text(encoding="utf-8").replace("\r\n", "\n"), expected_cue)


if __name__ == "__main__":
    unittest.main()
