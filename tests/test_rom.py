import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom


class TestRomCheck(unittest.TestCase):
    def test_wrong_or_missing_dump_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            listing = Path(tmp) / "rom.sha1"
            for name in ("README.md", "no-such-file"):
                listing.write_text(f"{'0' * 40}  {name}\n", encoding="utf-8")
                with self.assertRaises(SystemExit):
                    check_rom.check(listing)

    def test_all_three_tracks_listed(self):
        lines = [l for l in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines() if l and l[0] != "#"]
        self.assertEqual([l[-13:] for l in lines], [f"(Track {n}).bin" for n in (1, 2, 3)])


if __name__ == "__main__":
    unittest.main()
