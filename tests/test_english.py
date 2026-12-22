"""The English side: encoder, box widths, and a full insertion of the current script."""
import struct
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import en  # noqa: E402
import fit  # noqa: E402
import insert  # noqa: E402


class English(unittest.TestCase):
    def run_tool(self, name):
        r = subprocess.run([sys.executable, "-X", "utf8", ROOT / "tools" / name], cwd=ROOT, capture_output=True,
                           text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_encoder(self):
        self.run_tool("en.py")

    def test_width_gate(self):
        self.run_tool("fit.py")

    def test_speakers(self):
        self.run_tool("debug/speakers.py")

    def test_wrap(self):
        sid = "GMAIN_0008F8"  # dialogue window
        text = fit.layout(sid, "The quick brown fox jumps over the lazy dog and runs away.{wait}{page}Bye.")
        self.assertIn("{nl}", text)
        self.assertEqual(text.replace("{nl}", " "), "The quick brown fox jumps over the lazy dog and runs away.{wait}{page}Bye.")
        self.assertEqual(fit.problems(sid, text), [])
        self.assertTrue(fit.problems(sid, "W" * 40))

    def test_insert(self):
        files, _ = insert.build_files(insert.english())
        self.assertIn(insert.EXE, files)
        self.assertIn(insert.TITLE, files)

    def test_suffix_patch_keeps_saves(self):
        """The patch at 0x800ab20c must still save ra and s2, else New Game freezes after the name confirm."""
        title = insert.build_files(insert.english())[0][insert.TITLE]
        words = {w for (w,) in struct.iter_unpack("<I", title[0x800AB20C - 0x800A3000: 0x800AB2A0 - 0x800A3000])}
        self.assertLessEqual({0xAFBF002C, 0xAFB20028}, words)

    def test_name_entry_strings(self):
        """TITLE.BIN name/suffix/color/month strings are pure ASCII and fit the 14 B prince struct."""
        title = {e["id"]: e for e in insert.entries("title")}
        for sid in en.RAW_ASCII_IDS:
            text = title[sid]["en"]
            self.assertTrue(text, sid)
            raw = text.encode("ascii")
            self.assertTrue(all(0x20 <= b < 0x80 for b in raw), (sid, text))
            if 0x112C <= int(sid.split("_")[1], 16) <= 0x11A4:
                self.assertLessEqual(len(raw), 5, (sid, text))
            else:
                self.assertLessEqual(len(raw), 12, (sid, text))

    def test_romcheck(self):
        self.run_tool("romcheck.py")

    def test_spill(self):
        """The two bytes left behind find the string the way asm/vwf.asm does."""
        en.spilled.clear()
        text = en.encode("A whole string,{nl}with codes.")
        for _ in range(en.DICT_MAX - len(en.load_dict())):
            mode, lead, trail = en.spill(text)
            self.assertTrue(0x81 <= lead <= 0x83 and 0 < trail < 0x40)
        self.assertFalse(en.can_spill())
        table = en.font_blob(bytes(en.F_WIDTH))[en.F_DICT:]
        off = struct.unpack_from("<H", table, 2 * (124 + 64 * (lead - 0x81) + trail))[0]
        self.assertEqual(table[off:off + len(text)], text[1:] + b"\0")
        en.spilled.clear()


if __name__ == "__main__":
    unittest.main()
