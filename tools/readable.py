"""The Japanese as a translator reads it, from the byte-exact form in script/*.json.

    python -X utf8 tools/readable.py        # self-test, and work/read/<stem>.txt for reading

Font-mode codes go, kana show in the bank they are drawn in, escaped Shift-JIS pairs become characters, ∥ and ■ are
the game's own !! and heart glyphs, and the fixed 王子様/王子/冒険 macros are spelled out (English writes its own words)."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MACRO = {"00": "王子様", "01": "王子", "02": "冒険"}
VOICED = "がぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽ"  # bytes 0x61..0x79
PIECE = re.compile(r"\{(\w+)(?::([0-9A-Fa-f]*))?\}|\[([89EF][0-9A-F])\]\[([0-9A-F]{2})\]|\[([0-9A-F]{2})\]|([^{\[]+|.)", re.S)
GLYPHS = str.maketrans({"∥": "‼", "■": "♥"})
PRINTF = {"％べ": "%s"}  # 0x25 0x73 before the kana table


def katakana(text):
    return "".join(chr(ord(c) + 0x60) if "ぁ" <= c <= "ゖ" else c for c in text)


def readable(jp, printf=False):
    """Control tokens stay as they are, {nl} included."""
    if printf:
        for raw, shown in PRINTF.items():
            jp = jp.replace(raw, shown)
    out, bank = [], str
    for name, arg, hi, lo, one, text in PIECE.findall(jp):
        if name in ("hira", "kata"):
            bank = katakana if name == "kata" else str
        elif name in ("half", "full", "suppress"):
            pass
        elif name == "hsp":
            out.append(" ")
        elif name == "ellip":
            out.append("…")
        elif name == "macro":
            out.append(MACRO[arg])
        elif name:
            out.append("{%s:%s}" % (name, arg) if arg else "{%s}" % name)
        elif hi:
            pair = bytes([int(hi, 16), int(lo, 16)])
            try:
                out.append(pair.decode("cp932"))
            except UnicodeDecodeError:
                out.append(byte(int(hi, 16), bank) + byte(int(lo, 16), bank))
        elif one:
            out.append(byte(int(one, 16), bank))
        else:
            out.append(bank(text))
    return "".join(out).translate(GLYPHS)


def byte(b, bank):
    if 0x61 <= b <= 0x79:
        return bank(VOICED[b - 0x61])
    return {0x7C: "ー", 0x7E: "〜"}.get(b, f"[{b:02X}]")


if __name__ == "__main__":
    assert readable("{kata}ちこり{hira}の{half}、{prince}{macro:01}") == "チコリの、{prince}王子"
    assert readable("{kata}[6B][82][CC]") == "ダの" and readable("え[7E]ッと∥") == "え〜ッと‼"
    assert readable("{cx:01}[81][69]％べ月", True) == "{cx:01}（%s月"
    sys.path.append(str(ROOT / "tools"))
    import fit
    out = ROOT / "work/read"
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for sid, e in fit.entries().items():
        files.setdefault(sid.rsplit("_", 1)[0].lower(), []).append(f"{sid}|" + readable(e["jp"]).replace("{nl}", "/"))
    for stem, rows in files.items():
        (out / f"{stem}.txt").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    left = [r for rows in files.values() for r in rows if re.search(r"\[[0-9A-F]{2}\]", r)]
    print("selftest ok;", len(left), "strings with raw bytes left", left[:5])
