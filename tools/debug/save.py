"""PS1 memory card save editor for Next King: Koi no Sennen Oukoku (SLPS-00858).

    python -X utf8 tools/debug/save.py list CARD.mcd
    python -X utf8 tools/debug/save.py edit BASE.mcd OUT.mcd [--slot 0] [--month M] [--day D]
                                       [--turn T] [--phase P] [--dest ID] [--unlock-all]
                                       [--patch OFF=HEXBYTES]...

Reads a game-written PS1 .mcd card, modifies the save slot and/or NEXTSYS block,
recomputes the game's byte-sum checksum (0x8002caac / 0x8002cad8), and updates directory
frame XOR checksums. Never starts from an all-zero card.
"""
import argparse
import struct
import sys

BLOCK_SIZE = 0x2000
FRAME_SIZE = 0x80
SLOT_PREFIX = b"BISLPS-00858NEXT000"
SYS_NAME = b"BISLPS-00858NEXTSYS"
PAYLOAD_OFF = 0x200
GAME_PAYLOAD_LEN = 0xC80
GAME_CKSUM_OFF = 0xC7C
SYS_CKSUM_OFF = 0x18


def frame_xor(data, off):
    x = 0
    for b in data[off : off + 0x7F]:
        x ^= b
    data[off + 0x7F] = x


def find_files(card):
    out = []
    for i in range(1, 16):
        off = i * FRAME_SIZE
        state = card[off]
        if state not in (0x51, 0x52, 0x53):
            continue
        name = bytes(card[off + 0x0A : off + 0x1E]).split(b"\x00", 1)[0]
        out.append((i, state, name))
    return out


def fix_game_checksum(card, block_idx):
    base = block_idx * BLOCK_SIZE + PAYLOAD_OFF
    s = sum(card[base : base + GAME_CKSUM_OFF]) & 0xFFFFFFFF
    struct.pack_into("<I", card, base + GAME_CKSUM_OFF, s)
    return s


def fix_sys_checksum(card, block_idx):
    base = block_idx * BLOCK_SIZE + PAYLOAD_OFF
    s = sum(card[base : base + SYS_CKSUM_OFF]) & 0xFFFFFFFF
    struct.pack_into("<I", card, base + SYS_CKSUM_OFF, s)
    return s


def cmd_list(args):
    card = bytearray(open(args.card, "rb").read())
    if len(card) != 16 * BLOCK_SIZE:
        sys.exit(f"bad card size {len(card)} (expected {16 * BLOCK_SIZE})")
    files = find_files(card)
    if not files:
        print("(empty card)")
        return
    for blk, state, name in files:
        base = blk * BLOCK_SIZE + PAYLOAD_OFF
        if name.startswith(SLOT_PREFIX):
            stored = struct.unpack_from("<I", card, base + GAME_CKSUM_OFF)[0]
            calc = sum(card[base : base + GAME_CKSUM_OFF]) & 0xFFFFFFFF
            turn, phase, day, month, loop = card[base + 4 : base + 9]
            dest = struct.unpack_from("<I", card, base + 0xC20)[0]
            print(
                f"blk {blk:2d} {name.decode('ascii', 'replace'):21s} "
                f"turn={turn} phase={phase} {month}/{day} state={loop} dest={dest} "
                f"cksum={'ok' if stored == calc else f'BAD({stored:08x}!={calc:08x})'}"
            )
        elif name == SYS_NAME:
            stored = struct.unpack_from("<I", card, base + SYS_CKSUM_OFF)[0]
            calc = sum(card[base : base + SYS_CKSUM_OFF]) & 0xFFFFFFFF
            flags = card[base + 0x14]
            print(
                f"blk {blk:2d} {name.decode('ascii', 'replace'):21s} "
                f"flags=0x{flags:02x} cksum={'ok' if stored == calc else f'BAD({stored:08x}!={calc:08x})'}"
            )
        else:
            print(f"blk {blk:2d} {name.decode('ascii', 'replace'):21s} (other)")


def cmd_edit(args):
    card = bytearray(open(args.base, "rb").read())
    if len(card) != 16 * BLOCK_SIZE:
        sys.exit(f"bad card size {len(card)} (expected {16 * BLOCK_SIZE})")
    files = find_files(card)
    game_blocks = [(blk, name) for blk, _, name in files if name.startswith(SLOT_PREFIX)]
    sys_blocks = [blk for blk, _, name in files if name == SYS_NAME]
    if args.slot is not None or any(
        x is not None for x in (args.month, args.day, args.turn, args.phase, args.dest, args.patch)
    ):
        idx = args.slot or 0
        if idx >= len(game_blocks):
            sys.exit(f"no game slot #{idx} in {args.base} (found {len(game_blocks)})")
        blk, name = game_blocks[idx]
        base = blk * BLOCK_SIZE + PAYLOAD_OFF
        if args.turn is not None:
            card[base + 0x004] = args.turn & 0xFF
        if args.phase is not None:
            card[base + 0x005] = args.phase & 0xFF
        if args.day is not None:
            card[base + 0x006] = args.day & 0xFF
        if args.month is not None:
            card[base + 0x007] = args.month & 0xFF
        if args.dest is not None:
            struct.pack_into("<I", card, base + 0xC20, args.dest & 0xFFFFFFFF)
        for p in args.patch or []:
            off_s, hex_s = p.split("=", 1)
            off = int(off_s, 16)
            bs = bytes.fromhex(hex_s)
            if off < 0 or off + len(bs) > GAME_CKSUM_OFF:
                sys.exit(f"patch offset 0x{off:x}+{len(bs)} outside payload 0..0x{GAME_CKSUM_OFF:x}")
            card[base + off : base + off + len(bs)] = bs
        s = fix_game_checksum(card, blk)
        frame_xor(card, blk * FRAME_SIZE)
        print(f"updated {name.decode('ascii')} (blk {blk}) cksum=0x{s:08x}")
    if args.unlock_all:
        if not sys_blocks:
            sys.exit(f"no {SYS_NAME.decode()} block in {args.base}")
        blk = sys_blocks[0]
        base = blk * BLOCK_SIZE + PAYLOAD_OFF
        for i in range(13):
            card[base + 0x04 + i] = 3
        card[base + 0x14] |= 0x20
        s = fix_sys_checksum(card, blk)
        frame_xor(card, blk * FRAME_SIZE)
        print(f"updated {SYS_NAME.decode()} (blk {blk}) unlock-all cksum=0x{s:08x}")
    open(args.out, "wb").write(card)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_ls = sub.add_parser("list")
    p_ls.add_argument("card")
    p_ls.set_defaults(func=cmd_list)
    p_ed = sub.add_parser("edit")
    p_ed.add_argument("base")
    p_ed.add_argument("out")
    p_ed.add_argument("--slot", type=int, default=None)
    p_ed.add_argument("--month", type=int, default=None)
    p_ed.add_argument("--day", type=int, default=None)
    p_ed.add_argument("--turn", type=int, default=None)
    p_ed.add_argument("--phase", type=int, default=None)
    p_ed.add_argument("--dest", type=int, default=None)
    p_ed.add_argument("--unlock-all", action="store_true")
    p_ed.add_argument("--patch", action="append", help="HEXOFF=HEXBYTES inside 0x000..0xc7c payload")
    p_ed.set_defaults(func=cmd_edit)
    a = ap.parse_args(argv)
    a.func(a)


if __name__ == "__main__":
    main()
