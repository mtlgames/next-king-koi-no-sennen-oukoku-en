"""Independent review of translated batches or story chapters by the review agent (docs/decisions.md D8).

    python -X utf8 tools/review.py b008 b009 ...              # work/review/<batch>.txt -> work/review/<batch>.md
    python -X utf8 tools/review.py --story NAME ...           # work/qa/story/chapters/NAME.txt -> work/qa/story/reports/NAME.md

The reviewer can't open files, so the whole brief goes into the prompt. A finished report is not run again."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
AGENT = "antigravity:gemini-helium-high"
STORY = ROOT / "work/qa/story"


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def prompt(name, story):
    if story:
        parts = [read("docs/story-reviewer-brief.md"), read("docs/synopsis.md")]
        text = (STORY / f"chapters/{name}.txt").read_text(encoding="utf-8")
    else:
        parts = [read("docs/reviewer-brief.md")]
        subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "pairs", name, "--out",
                        f"work/review/{name}.txt"], cwd=ROOT, check=True, capture_output=True)
        text = read(f"work/review/{name}.txt")
        parts.append("# Speakers (id, speaker)\n" + "".join(
            f"{r[0]} {r[1]}\n" for r in (x.split("\t") for x in read(f"work/tl/{name}.tsv").splitlines()) if r[1]))
    parts += [read("docs/style-reference.md"), read("glossary.md")]
    return ("Everything you need is in this prompt: do not open files, do not run commands. Write the report only.\n\n"
            + "\n\n---\n\n".join([*parts, "# TEXT TO REVIEW\n" + text]))


def review(name, story):
    out = STORY / f"reports/{name}.md" if story else ROOT / f"work/review/{name}.md"
    if out.is_file():
        return f"{name}: already reviewed"
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_suffix(".part")
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), AGENT, "--out",
                        str(part)], input=prompt(name, story), text=True, encoding="utf-8", capture_output=True, cwd=ROOT)
    if r.returncode or "Assessment" not in part.read_text(encoding="utf-8"):
        return f"{name}: FAILED {r.returncode} {r.stderr[-300:]}"
    part.replace(out)
    return f"{name}: {out.read_text(encoding='utf-8').split('Assessment')[-1].strip()[:200]}"


if __name__ == "__main__":
    story = "--story" in sys.argv
    names = [a for a in sys.argv[1:] if a != "--story"]
    with ThreadPoolExecutor(4) as pool:
        for line in pool.map(lambda n: review(n, story), names):
            print(line, flush=True)
