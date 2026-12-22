"""Text coverage run: draw every string of build/strings.tsv through the game's text engine in the test room.

    python -X utf8 tools/debug/cover.py [--jobs 4]     # then: tools/sk.py textcover.py work/qa/cover build/strings.tsv

Each text box the test room opens gets the next string's built bytes (spilled strings and dictionary codes included)
in place of its own, and logs "TEXT <strings.tsv address>". Every 100th box is shot for a look.
"""
import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from codec import default_codec  # noqa: E402
from extract import JP_CHAR_RE, TARGETS, read_cstr_with_ctrl  # noqa: E402

OUT = ROOT / "work/qa/cover"

LUA = """local S = {
%s
}
local AT = 0x800f0000 -- slot 3, empty in the test room
local i, waited = 1, 0
L.on_exec(0x80028a50, function()
  if i > #S then return end
  local m, o = PCSX.getMemPtr(), AT %% 0x200000
  for h in S[i][2]:gmatch("%%x%%x") do
    m[o] = tonumber(h, 16)
    o = o + 1
  end
  m[o] = 0
  PCSX.getRegisters().GPR.n.a1 = AT
  L.log("TEXT " .. S[i][1])
  if i %% 100 == 1 then L.shot("s" .. S[i][1] .. ".png") end
  i, waited = i + 1, 0
end)
local f = 0
L.on_frame(function()
  waited, f = waited + 1, f + 1
  if f %% 500 == 0 then
    L.log(string.format("F %%d i=%%d pc=%%08x", f, i, PCSX.getRegisters().pc))
    L.shot("f.png")
  end
  if i > #S or waited > 3000 then
    L.log(string.format("COVER_END %%d/%%d", i - 1, #S))
    L.stop()
  end
end)
"""


def script_jp():
    return {e["id"]: e["jp"] for f in (ROOT / "script").glob("*.json")
            for e in json.loads(f.read_text(encoding="utf-8")) if isinstance(e, dict)}


def rows():
    """[(address column, built bytes as hex)] for every row of build/strings.tsv."""
    codec, files, jp = default_codec(), {}, script_jp()
    out = []
    for line in (ROOT / "build/strings.tsv").read_text(encoding="utf-8").splitlines():
        sid, addr = line.split("\t")
        _, rel, base = TARGETS[int(addr[:2], 16) - 0x80][:3]
        if rel not in files:
            built = ROOT / "work/build/next-king_en" / rel
            files[rel] = (built if built.exists() else ROOT / "work/tree" / rel).read_bytes()
        va = (0x80000000 if rel.startswith("SLPS") else base & 0xFF000000) | int(addr[2:], 16)
        got = read_cstr_with_ctrl(files[rel], va - base, len(files[rel]), codec)
        if got is None:
            sys.exit(f"{sid}: no terminated string at {rel} {va:#x}")
        raw = got[0].rstrip(b"\0")
        if "{str}" in jp[sid]:  # 0x12 pops a battle-time string the test room never pushed: the draw would hang
            raw = raw.replace(b"\x12", b" ")
        out.append((addr, raw.hex()))
    return out


def jp_left():
    """1 when a built string still holds the original Japanese and docs/jp_kept.tsv doesn't list it."""
    ids = dict(x.split("\t")[::-1] for x in (ROOT / "build/strings.tsv").read_text(encoding="utf-8").splitlines())
    jp = script_jp()
    known = ROOT / "docs/jp_kept.tsv"
    kept = {x.split("\t")[0] for x in known.read_text(encoding="utf-8").splitlines()} if known.exists() else set()
    codec = default_codec()
    left = [ids[a] for a, h in rows()
            if JP_CHAR_RE.search(jp[ids[a]]) and codec.decode(bytes.fromhex(h)) == jp[ids[a]] and ids[a] not in kept]
    print(f"jp_left: {len(left)} built strings unchanged from the Japanese {left[:20]}")
    return bool(left)


def run(n, chunk):
    """Run the chunk; when a draw hangs the emulator (test room has none of the string's run-time state), record it
    in hung.tsv and resume after it. Returns the hung addresses."""
    hung, run_no = [], 0
    while chunk:
        out = OUT / f"viewer{n}_{run_no}"
        out.mkdir(parents=True, exist_ok=True)
        lua = out / "cover.lua"
        lua.write_text(LUA % "\n".join(f'{{"{a}","{h}"}},' for a, h in chunk), encoding="utf-8")
        (out / "strings.tsv").write_bytes((ROOT / "build/strings.tsv").read_bytes())
        (out / "log.txt").unlink(missing_ok=True)
        subprocess.run(
            [sys.executable, "-X", "utf8", str(ROOT / "tools/sk.py"), "emu.py", "build/next-king_en.cue", "--out",
             str(out), "--debugger", "--script", "tools/debug/warp.lua", "--script", str(lua), "--var", "SCENE='test2'",
             "--frames", str(2000 + 40 * len(chunk)), "--mash", "12", "--mash-key", "circle", "--stall", "25"],
            cwd=ROOT, capture_output=True, text=True,
        )
        done = sum(x.startswith("TEXT ") for x in (out / "log.txt").read_text(errors="replace").splitlines())
        if not done:
            sys.exit(f"viewer{n}: no progress in {out}")
        if done < len(chunk):
            hung.append(chunk[done - 1][0])
        chunk, run_no = chunk[done:], run_no + 1
    return hung


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--limit", type=int, help="first N strings only")
    ap.add_argument("--jp", action="store_true", help="no run: fail on built strings that still decode to Japanese")
    a = ap.parse_args()
    if a.jp:
        sys.exit(jp_left())
    todo = rows()[: a.limit]
    with ThreadPoolExecutor(a.jobs) as pool:
        hung = [h for hs in pool.map(run, range(a.jobs), [todo[i :: a.jobs] for i in range(a.jobs)]) for h in hs]
    ids = dict(x.split("\t")[::-1] for x in (ROOT / "build/strings.tsv").read_text(encoding="utf-8").splitlines())
    (OUT / "hung.tsv").write_text("".join(f"{ids[h]}\t{h}\n" for h in hung), encoding="utf-8")
    print(f"{len(todo)} strings, {len(hung)} draws hung: {OUT / 'hung.tsv'}")
