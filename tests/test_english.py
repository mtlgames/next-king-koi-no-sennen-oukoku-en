"""The English side: encoder, box widths, and a full insertion of the current script."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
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


if __name__ == "__main__":
    unittest.main()
