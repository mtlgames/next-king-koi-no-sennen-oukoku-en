"""Phase 4 extraction tests: roundtrip encode(decode()) == orig bytes, ref verification, and coverage."""
import json
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import codec as codec_mod
import extract
from tbl import Table

REQUIRED_FIELDS = {"id", "file", "offset", "addr", "raw_len", "max", "kind", "refs", "jp", "en", "status"}


class TestExtract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.codec = codec_mod.default_codec()
        cls.script_dir = ROOT / "script"
        cls.tree = ROOT / "work/tree"
        cls.by_stem = {}
        cls.bins = {}
        for stem, rel_path, ram_base, data_ranges, code_ranges in extract.TARGETS:
            path = cls.script_dir / f"{stem}.json"
            assert path.is_file(), f"missing {path}; run python -X utf8 tools/extract.py"
            cls.by_stem[stem] = json.loads(path.read_text(encoding="utf-8"))
            cls.bins[stem] = (rel_path, ram_base, data_ranges, code_ranges, (cls.tree / rel_path).read_bytes())

    def test_tbl_and_codec_synthetic_roundtrip(self):
        # Verify base tbl loads cleanly via tbl.py and handles known entries
        t = Table.load(ROOT / "tbl/jp.tbl")
        self.assertEqual(t.dec[b"\xB1"], "あ")
        self.assertEqual(t.ctrl[b"\x1F"], ("macro", 1))
        self.assertEqual(t.ctrl[b"\x00"], ("end", 0))

        # Stateful edge cases: bank switches, width modes, special bytes, 0x00 ctrl arg, redundant SJIS
        samples = [
            b"\x89\xa4\x8e\x71\x04\xa4\x05\xb1\x02\xb1\x01\xb1",  # full + half punct + hira + kata + hira
            b"\x15\x1f\x00\x09",                                  # {prince}{macro:00}{wait} (0x00 arg!)
            b"\x0c\x00\x0e\x01\x13\x00\x11\x00\x16\x04",          # 0x00 args + 0x04 arg inside 0x16
            b"\x60\x7a\x7a\xa0\x03\x41\x42\xff\x05\x41",          # specials + suppress mode + fullwidth
            b"\x82\xa0\x81\x40\x81\x5b\x81\x46\x81\x45",          # redundant 2-byte SJIS in hira mode
            bytes.fromhex("042021415a05617902617901b1dd"),        # half ASCII + voiced hira/kata + kana
        ]
        for raw in samples:
            dec = self.codec.decode(raw)
            enc = self.codec.encode(dec)
            self.assertEqual(enc, raw, f"roundtrip failed for {raw.hex()} -> {dec!r} -> {enc.hex()}")

    def test_all_script_files_roundtrip_and_refs(self):
        seen_ids = set()
        total_entries = 0
        total_refs = 0

        for stem, entries in self.by_stem.items():
            rel_path, ram_base, data_ranges, code_ranges, buf = self.bins[stem]
            seen_offs = set()
            self.assertTrue(len(entries) > 0, f"{stem}.json is empty")

            for e in entries:
                total_entries += 1
                missing = REQUIRED_FIELDS - set(e.keys())
                self.assertFalse(missing, f"{e.get('id')}: missing fields {missing}")
                self.assertNotIn(e["id"], seen_ids, f"duplicate id {e['id']}")
                seen_ids.add(e["id"])

                off = int(e["offset"], 16)
                addr = int(e["addr"], 16)
                raw_len = e["raw_len"]
                self.assertEqual(addr, ram_base + off, f"{e['id']}: addr mismatch")
                self.assertEqual(e["file"], rel_path, f"{e['id']}: file mismatch")
                self.assertNotIn(off, seen_offs, f"{e['id']}: duplicate offset {e['offset']}")
                seen_offs.add(off)

                raw = buf[off : off + raw_len]
                self.assertEqual(len(raw), raw_len, f"{e['id']}: truncated at EOF")
                if e["kind"] == "inline":
                    self.assertIsNotNone(e["max"], f"{e['id']}: inline entry needs max")
                    self.assertLessEqual(raw_len, e["max"], f"{e['id']}: inline exceeds max")
                else:
                    self.assertLess(off + raw_len, len(buf), f"{e['id']}: missing NUL at EOF")
                    self.assertEqual(buf[off + raw_len], 0, f"{e['id']}: missing trailing NUL")

                # Byte-exact encode(decode()) roundtrip
                enc = self.codec.encode(e["jp"])
                self.assertEqual(enc, raw, f"{e['id']}: roundtrip mismatch ({enc.hex()} != {raw.hex()})")

                # Verify every recorded reference points to this exact address in the original binary
                for ref in e["refs"]:
                    total_refs += 1
                    rtype = ref["type"]
                    if rtype == "word":
                        roff = int(ref["off"], 16)
                        w = struct.unpack_from("<I", buf, roff)[0]
                        self.assertEqual(w, addr, f"{e['id']}: word ref @{ref['off']} holds {w:#x}, expected {addr:#x}")
                    elif rtype == "lui":
                        lui_o = int(ref["lui_off"], 16)
                        lo_o = int(ref["lo_off"], 16)
                        lui_insn = struct.unpack_from("<I", buf, lui_o)[0]
                        lo_insn = struct.unpack_from("<I", buf, lo_o)[0]
                        self.assertEqual(lui_insn >> 26, 0x0F, f"{e['id']}: bad lui @{ref['lui_off']}")
                        hi = (lui_insn & 0xFFFF) << 16
                        op = lo_insn >> 26
                        imm = lo_insn & 0xFFFF
                        simm = imm - 0x10000 if imm & 0x8000 else imm
                        got = (hi + imm) if op == 0x0D else (hi + simm)
                        self.assertEqual(got, addr, f"{e['id']}: lui pair @{ref['lui_off']}/{ref['lo_off']} gives {got:#x}, expected {addr:#x}")
                    elif rtype == "inline":
                        self.assertIsInstance(ref["stride"], int)
                        self.assertIsInstance(ref["field_len"], int)
                    else:
                        self.fail(f"{e['id']}: unknown ref type {rtype!r}")

        self.assertGreater(total_entries, 7000)
        self.assertGreater(total_refs, 5000)

    def test_no_text_missed_behind_code(self):
        """Strings the code points at (lui + addiu) must be extracted wherever they sit, also outside data_ranges."""
        missed = []
        for stem, entries in self.by_stem.items():
            _, ram_base, _, code_ranges, buf = self.bins[stem]
            known = {int(e["offset"], 16) for e in entries}
            refs = extract.scan_refs(buf, ram_base, extract.non_code_ranges(len(buf), code_ranges), code_ranges,
                                     word_ref_ranges=[])
            for off, rs in refs.items():
                if off in known or not any(r["op"] == "addiu" for r in rs) \
                        or extract.in_ranges(off, extract.NON_TEXT_RANGES.get(stem, [])):
                    continue
                res = extract.read_cstr_with_ctrl(buf, off, len(buf), self.codec)
                if res and len(res[0]) >= 8 and extract.is_clean_unreferenced_jp(res[0], self.codec):
                    missed.append(f"{stem} {off:#x} {self.codec.decode(res[0])[:60]}")
        self.assertEqual(missed, [])

    def test_data_ranges_fully_covered_for_text(self):
        """Every valid translatable text string targeted by a ref or clean JP run in .data/.sdata must be extracted."""
        for stem, entries in self.by_stem.items():
            rel_path, ram_base, data_ranges, code_ranges, buf = self.bins[stem]
            covered_spans = []
            for e in entries:
                off = int(e["offset"], 16)
                end = off + e["raw_len"] + (0 if e["kind"] == "inline" else 1)
                covered_spans.append((off, end))
            covered_spans.sort()

            def is_covered(pos: int) -> bool:
                for s, e in covered_spans:
                    if s <= pos < e:
                        return True
                    if s > pos:
                        return False
                return False

            # Check every gap inside data_ranges for unexplained clean JP strings
            uncovered_hits = []
            for lo, hi in data_ranges:
                if extract.in_ranges(lo, extract.NON_TEXT_RANGES.get(stem, [])):
                    continue
                cur = lo
                gaps = []
                for s, e in covered_spans:
                    if e <= cur:
                        continue
                    if s >= hi:
                        break
                    if s > cur:
                        gaps.append((cur, min(s, hi)))
                    cur = max(cur, e)
                if cur < hi:
                    gaps.append((cur, hi))

                for gs, ge in gaps:
                    pos = gs
                    while pos < ge:
                        if buf[pos] == 0 or extract.in_ranges(pos, extract.NON_TEXT_RANGES.get(stem, [])):
                            pos += 1
                            continue
                        res = extract.read_cstr_with_ctrl(buf, pos, ge, self.codec)
                        if res is None:
                            break
                        raw, end_after_nul = res
                        if extract.is_clean_unreferenced_jp(raw, self.codec):
                            ok, status, _ = extract.looks_like_text(raw, self.codec, stem, pos)
                            if ok and status == "todo":
                                uncovered_hits.append((hex(pos), self.codec.decode(raw)[:40]))
                        pos = end_after_nul

            self.assertEqual(uncovered_hits, [], f"{stem}: uncovered JP text in data_ranges: {uncovered_hits[:10]}")

            # Also verify every inline BTL.BIN table entry is covered
            for start_off, count, stride, field_len, _ in extract.INLINE_TABLES.get(stem, []):
                for idx in range(count):
                    off = start_off + idx * stride
                    self.assertTrue(is_covered(off), f"{stem}: inline entry @{off:#x} not covered")


if __name__ == "__main__":
    unittest.main()
