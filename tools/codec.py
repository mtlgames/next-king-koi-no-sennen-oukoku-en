"""Stateful text codec matching Next King's SLPS_008.58 string renderer (0x80028a50).

Reads character tables from tbl/jp.tbl, tbl/jp_kata.tbl, and tbl/jp_half.tbl so all mappings live
in tbl/. Guarantees byte-exact roundtrip: encode_jp(decode_jp(raw)) == raw for any byte sequence.

State initialized at the start of every string (0x80028a50):
- bank = 1 (hiragana; {hira}=0x01 sets 1, {kata}=0x02 sets 0)
- width_mode = 2 (full-width; {suppress}=0x03 sets 0, {half}=0x04 sets 1, {full}=0x05 sets 2)
Special intercepts handled before mode dispatch:
- 0x60 -> {hsp} (half-width space 0x20)
- 0x7a -> {ellip} (full-width ellipsis 0x8163)
- 0xa0 -> {a0} (0xffa4 via 0x80027c0c)
- 0x81..0x9f, 0xe0..0xff always decode as 2-byte Shift-JIS regardless of width_mode.
"""
import re
from pathlib import Path

from tbl import Table

ROOT = Path(__file__).resolve().parents[1]
TBL_DIR = ROOT / "tbl"

SPECIAL_DEC = {0x60: "{hsp}", 0x7A: "{ellip}", 0xA0: "{a0}"}
SPECIAL_ENC = {"hsp": b"\x60", "ellip": b"\x7a", "a0": b"\xa0"}

TOKEN_RE = re.compile(r"\{([a-zA-Z0-9_]+)(?::([0-9A-Fa-f]*))?\}|\[([0-9A-Fa-f]{2})\]")


class NextKingCodec:
    def __init__(self, tbl_dir: Path = TBL_DIR):
        self.base = Table.load(tbl_dir / "jp.tbl")
        self.kata = Table.load(tbl_dir / "jp_kata.tbl")
        self.half = Table.load(tbl_dir / "jp_half.tbl")

        # Control code tables (1-byte codes 0x00..0x1f)
        self.ctrl_dec = {k[0]: v for k, v in self.base.ctrl.items() if len(k) == 1}
        self.ctrl_enc = {name: (code[0], argc) for name, (code, argc) in self.base.ctrl_enc.items()}

        # Build mode-specific single-byte maps and 2-byte Shift-JIS maps
        self.sjis_dec = {k: v for k, v in self.base.dec.items() if len(k) == 2}
        self.sjis_enc = {}
        for k, v in self.sjis_dec.items():
            self.sjis_enc.setdefault(v, k)

        self.fw_hira_dec = {k[0]: v for k, v in self.base.dec.items() if len(k) == 1 and k[0] not in SPECIAL_DEC}
        self.fw_hira_enc = {}
        for b, v in self.fw_hira_dec.items():
            self.fw_hira_enc.setdefault(v, b)

        self.fw_kata_dec = dict(self.fw_hira_dec)
        for k, v in self.kata.dec.items():
            if len(k) == 1 and k[0] not in SPECIAL_DEC:
                self.fw_kata_dec[k[0]] = v
        self.fw_kata_enc = {}
        for b, v in self.fw_kata_dec.items():
            self.fw_kata_enc.setdefault(v, b)

        self.half_dec = {k[0]: v for k, v in self.half.dec.items() if len(k) == 1 and k[0] not in SPECIAL_DEC}
        self.half_enc = {}
        for b, v in self.half_dec.items():
            self.half_enc.setdefault(v, b)

    def _mode_maps(self, width_mode: int, bank: int):
        if width_mode == 2:
            if bank == 1:
                return self.fw_hira_dec, self.fw_hira_enc
            return self.fw_kata_dec, self.fw_kata_enc
        if width_mode == 1:
            return self.half_dec, self.half_enc
        return {}, {}

    def _update_state(self, name: str, width_mode: int, bank: int):
        if name == "hira":
            return width_mode, 1
        if name == "kata":
            return width_mode, 0
        if name == "suppress":
            return 0, bank
        if name == "half":
            return 1, bank
        if name == "full":
            return 2, bank
        return width_mode, bank

    def decode(self, data: bytes, include_end: bool = False) -> str:
        """Decode raw bytes (without trailing NUL unless include_end=True) to text."""
        out = []
        width_mode, bank = 2, 1
        i, n = 0, len(data)
        while i < n:
            b = data[i]
            if b in SPECIAL_DEC:
                out.append(SPECIAL_DEC[b])
                i += 1
                continue
            if b in self.ctrl_dec:
                name, argc = self.ctrl_dec[b]
                if b == 0 and not include_end:
                    break
                if argc:
                    args = data[i + 1 : i + 1 + argc]
                    if len(args) < argc:
                        # Truncated control arg: escape raw bytes for exact roundtrip
                        for x in data[i : i + 1 + len(args)]:
                            out.append(f"[{x:02X}]")
                        i = n
                        break
                    out.append(f"{{{name}:{args.hex().upper()}}}")
                    i += 1 + argc
                else:
                    out.append(f"{{{name}}}")
                    i += 1
                width_mode, bank = self._update_state(name, width_mode, bank)
                if b == 0:
                    break
                continue
            # Lead bytes 0x81..0x9f and 0xe0..0xff always route through Shift-JIS in 0x80028a50
            if (0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFF) and i + 1 < n:
                pair = data[i : i + 2]
                ch = self.sjis_dec.get(pair)
                if ch is not None:
                    _, enc1 = self._mode_maps(width_mode, bank)
                    # Canonical encode prefers 1-byte code if available in current state;
                    # escape 2-byte duplicate so encode(decode(raw)) == raw.
                    if ch in enc1 or self.sjis_enc.get(ch) != pair:
                        out.append(f"[{pair[0]:02X}][{pair[1]:02X}]")
                    else:
                        out.append(ch)
                else:
                    out.append(f"[{pair[0]:02X}][{pair[1]:02X}]")
                i += 2
                continue
            dec1, enc1 = self._mode_maps(width_mode, bank)
            ch = dec1.get(b)
            if ch is not None and enc1.get(ch) == b:
                out.append(ch)
            else:
                out.append(f"[{b:02X}]")
            i += 1
        return "".join(out)

    def encode(self, text: str) -> bytes:
        """Encode decoded JP text back to the exact original byte sequence."""
        out = bytearray()
        width_mode, bank = 2, 1
        i, n = 0, len(text)
        while i < n:
            m = TOKEN_RE.match(text, i)
            if m:
                if m[3] is not None:
                    out.append(int(m[3], 16))
                else:
                    name = m[1]
                    arg_hex = m[2] or ""
                    if name in SPECIAL_ENC:
                        if arg_hex:
                            raise ValueError(f"{{{name}}} takes no args in {text!r}")
                        out += SPECIAL_ENC[name]
                    elif name in self.ctrl_enc:
                        code, argc = self.ctrl_enc[name]
                        args = bytes.fromhex(arg_hex)
                        if len(args) != argc:
                            raise ValueError(f"{{{name}}} expects {argc} arg bytes in {text!r}")
                        out.append(code)
                        out += args
                        width_mode, bank = self._update_state(name, width_mode, bank)
                    else:
                        raise ValueError(f"unknown control {{{name}}} at {i} in {text!r}")
                i = m.end()
                continue
            ch = text[i]
            _, enc1 = self._mode_maps(width_mode, bank)
            if ch in enc1:
                out.append(enc1[ch])
            elif ch in self.sjis_enc:
                out += self.sjis_enc[ch]
            else:
                raise ValueError(f"unencodable {ch!r} (U+{ord(ch):04X}) in mode=({width_mode},{bank}) at {i} in {text!r}")
            i += 1
        return bytes(out)

    def visible_text(self, text: str) -> str:
        """Strip control/escape tokens for quick human inspection or classification."""
        return TOKEN_RE.sub("", text)


_DEFAULT_CODEC = None


def default_codec() -> NextKingCodec:
    global _DEFAULT_CODEC
    if _DEFAULT_CODEC is None:
        _DEFAULT_CODEC = NextKingCodec()
    return _DEFAULT_CODEC


if __name__ == "__main__":
    c = default_codec()
    sample = bytes.fromhex("89a48e71c0c1d604a405b5cfb4c0c1c99286b6d70d8e9fc989a4a60420914905728e9e619788c00421")
    dec = c.decode(sample)
    enc = c.encode(dec)
    assert enc == sample, (dec, enc.hex(), sample.hex())
    print("codec selftest ok:", dec)
