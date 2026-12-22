"""Words of the game's code and data changed for English, beside asm/vwf.asm: (file, RAM address, old, new).

tools/insert.py writes them; tools/debug/windows.py reads the code through patched(), so the width gate knows the
new sizes. `ori $a0/$a2, $zero, n` holds a window's x or width."""
import struct

EXE = "SLPS_008.58"
GAME, TITLE, GMAIN, GSUB, YAROH, WORLD, WEDD = (
    f"MOD/{x}.BIN" for x in ("GAME", "TITLE", "GMAIN", "GSUB", "YAROH", "WORLD", "WEDD")
)
WIDER = [
    (EXE, 0x8002FFB8, 0x340400E2, 0x340400A1), (EXE, 0x8002FFC0, 0x34060050, 0x3406008E),  # name tag, 80 -> 142 px inside 144 px frame
    (EXE, 0x8003008C, 0x340400E2, 0x340400A1), (EXE, 0x80030094, 0x34060050, 0x3406008E),
    (GAME, 0x800B0408, 0x34040070, 0x34040060),  # item name in the item ring, 96 -> 128 px
    (GAME, 0x800B0410, 0x34060060, 0x34060080),
    (GAME, 0x800C5B08, 0x00300030, 0x0030003C),  # Fast / Normal / Slow, 48 -> 60 px
    (GAME, 0x800AF8C4, 0x34060060, 0x34060070),  # debug menu, 96 -> 112 px
    (GAME, 0x800B1AD0, 0x34060028, 0x34060050),  # debug item menu, 40 -> 80 px
    (GAME, 0x800C3D04, 0x3405FFFF, 0x34050050),  # centred popups: y=80 so 3-row popups clear the y=144 name plate
    (TITLE, 0x800ACA6C, 0x34060038, 0x34060048),  # 1-3 months, 56 -> 72 px
    (TITLE, 0x800AE944, 0x3406001C, 0x34060020), (TITLE, 0x800AED24, 0x3406001C, 0x34060020),  # Back, 28 -> 32 px
    (GMAIN, 0x800E30C8, 0x34060034, 0x34060040), (GSUB, 0x800D1DBC, 0x34060034, 0x34060040),  # Look / Discard, 52 -> 64
    (GMAIN, 0x800FF554, 0x00300078, 0x003000A0),  # town menu, 120 -> 160 px
    (GMAIN, 0x800FF574, 0x00400060, 0x00400080),  # training menu, 96 -> 128 px
    (GMAIN, 0x800FFBA8, 0x00600038, 0x00600048), (GMAIN, 0x800FFBB0, 0x00400028, 0x00400030),  # Chamomile's quizzes
    # 0x800c3ce8(columns, rows) opens a centred window of 12 * columns + 4 px
    # item received/obtained popups, 10 -> 12 columns: item names reach 124 px, plus quotes and "!"
    (GAME, 0x800C4088, 0x3404000A, 0x3404000C), (GAME, 0x800C40E0, 0x3404000A, 0x3404000C),
    # GSUB popups, 10 -> 15 columns
    (GSUB, 0x800D63E0, 0x3404000A, 0x3404000F), (GSUB, 0x800D7610, 0x3404000A, 0x3404000F),
    (GSUB, 0x800DA128, 0x3404000A, 0x3404000F),
    (YAROH, 0x800D4A40, 0x3406003C, 0x34060048),  # Myeline / Mignonette / Both, 60 -> 72 px
    (WORLD, 0x800CB054, 0x3404006A, 0x34040060), (WORLD, 0x800CB05C, 0x3406006C, 0x34060080),  # map label, 108 -> 128
    # WEDD credits: 0x800cac10 centred lines using 3 * strlen(), wrong for VWF + dictionary strings.
    # Return x = 0 and let fit.py centre every line with {cx:NN} to exact pixel width.
    (WEDD, 0x800CAC10, 0x27BDFFE8, 0x03E00008), (WEDD, 0x800CAC14, 0xAFBF0010, 0x00001021),
    # Status screen: strcpy(slot, name) and a copied 王子 become sprintf(slot, "Prince %s", name). The lui/addiu of the
    # string at 0x800b39a8 stays: insert.py relocates it.
    (GAME, 0x800B3968, 0x0C00DB7C, 0x00B03021),  # addu $a2, $a1, $s0
    (GAME, 0x800B396C, 0x00B02821, 0x1000000E),  # b 0x800b39a8
    (GAME, 0x800B3970, 0x3C02800D, 0x00000000),
    (GAME, 0x800B39B0, 0x88E30003, 0x0C00DBA8),  # jal sprintf (0x80036ea0)
    (GAME, 0x800B39B4, 0x98E30000, 0x00E02821),  # move $a1, $a3
    (GAME, 0x800B39B8, 0x80E40004, 0x00002821),  # move $a1, $zero: the next call needs it
    (GAME, 0x800B39BC, 0xA84300D6, 0x00000000),
    (GAME, 0x800B39C0, 0xB84300D3, 0x00000000),
    (GAME, 0x800B39C4, 0xA04400D7, 0x00000000),
]


def patched(rel, buf, base):
    """buf (the original file, RAM address of offset 0 = base) with this file's words changed."""
    buf = bytearray(buf)
    for name, addr, old, new in WIDER:
        if name == rel:
            assert struct.unpack_from("<I", buf, addr - base)[0] == old, f"{rel} {addr:#x}"
            struct.pack_into("<I", buf, addr - base, new)
    return bytes(buf)
