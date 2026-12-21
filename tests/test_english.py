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
