"""Run a skill script from the repo root without shell expansion: python -X utf8 tools/sk.py emu.py ARGS..."""
import os
import subprocess
import sys

from skill import SKILL

if len(sys.argv) < 2:
    sys.exit(__doc__)
sys.exit(subprocess.run([sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", sys.argv[1]),
                         *sys.argv[2:]]).returncode)
