# Save file layout (PS1 memory card)

Verified from `SLPS_008.58` disassembly (`0x8002c924`, `0x8002caac`, `0x8002cad8`, `0x8002cbec`, `0x8002d000`) and
`MOD/GAME.BIN` (`0x800ab608`).

## Card structure (`.mcd`, 131,072 bytes = 16 blocks × 8,192 B)
- Block 0: PS1 memory card header + 15 directory entries (`0x80` B each at `0x80..0x7ff`).
  - Each directory entry byte `0x7f` is the XOR of bytes `0x00..0x7e`.
  - Filename at entry `+0x0a..+0x1d`:
    - Save slot: `BISLPS-00858NEXT000A` .. `BISLPS-00858NEXT000O` (template `0x80011094` + `'A' + slot`)
    - System file: `BISLPS-00858NEXTSYS` (`0x800110ac`)

## Save slot payload (`0xe80` bytes inside an `0x2000`-byte block)
- `0x000..0x1ff`: PS1 SC header (`SC`, icon count `0x13`, block count `0x01`, Shift-JIS label at `+0x04`, 16-color CLUT at `+0x60`, 3 × 16×16 4bpp icons at `+0x80`).
- `0x200..0xe7f` (`0xc80` bytes): literal copy of RAM `0x800969fc..0x8009767b`.
- **Checksum (`0x8002caac`):** `u32 sum(payload[0x000:0xc7c])` (unsigned 32-bit byte sum, LE), stored at `payload[0xc7c:0xc80]` (block offset `0xe7c`).

Key mapped offsets relative to `payload[0x000]` (RAM `0x800969fc`):
| Offset | RAM | Type | Meaning |
|---|---|---|---|
| `0x000` | `0x800969fc` | `u32` | Bad-end / game-over flag (`0` = normal) |
| `0x004` | `0x80096a00` | `u8` | Turn / week counter |
| `0x005` | `0x80096a01` | `u8` | Phase within turn (`0..2` board, `3` weekend/adventure) |
| `0x006` | `0x80096a02` | `u8` | Day |
| `0x007` | `0x80096a03` | `u8` | Month |
| `0x008` | `0x80096a04` | `u8` | Loop state (`4` = adventure, `5` = weekend) |
| `0x00c..0x01b` | `0x80096a08..` | `u32[4]` | Prince ID indices |
| `0x020..0x51f` | `0x80096a1c..` | `struct[4]` | 4 prince records (stride `0x140` = 320 B each) |
| `0xc20` | `0x8009761c` | `u32` | Current location / dungeon ID (`0..14`) |
| `0xc24..0xc33` | `0x80097620..` | `u32[4]` | Per-prince location/target slots |
| `0xc7c` | `0x80097678` | `u32` | Payload byte-sum checksum (`0x8002caac`) |

## System file payload (`BISLPS-00858NEXTSYS`)
- Starts at block offset `0x200` (after SC header):
  - `0x00..0x03`: header/version
  - `0x04..0x10`: `u8[13]` wedding album unlock bits (`1 | 2` -> copied to `0x80095888..0x80095894`)
  - `0x11..0x13`: options (`0x80095895..0x80095897`)
  - `0x14`: system flags (`0x80095898`, bit `0x20` = cleared/extra mode)
  - `0x18..0x1b`: **Checksum (`0x8002cad8`):** `u32 sum(sys[0x00:0x18])` (LE)
