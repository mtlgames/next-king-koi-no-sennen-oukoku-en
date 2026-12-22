"""One-command check, run by the pre-commit hook: batches.py lint and every test. Exit code gates the commit."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for cmd in (
    [sys.executable, "-X", "utf8", "tools/batches.py", "lint"],
    [sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", "tests"],
):
    rc = subprocess.run(cmd, cwd=ROOT).returncode
    if rc:
        sys.exit(rc)
