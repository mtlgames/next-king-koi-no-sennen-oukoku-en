; Latin ASCII name entry for MOD/TITLE.BIN (base 0x800a3000).
; Stores plain 1-byte ASCII (up to MAX_CHARS = 10 chars) in the name buffer [0x800bb458] + 0x2c
; and in prince + 0x0e (16 B) / main prince struct 0x80096a28 (14 B = 13 chars + NUL).
; Works with asm/vwf.asm sub_enter so {prince}, {c14}, {c16}, {str} draw ASCII proportionally
; when called from English mode-3 strings, and with GAME.BIN's sprintf(slot, "Prince %s", name).

.psx
.open TITLE_IN, TITLE_OUT, 0x800a3000

MAX_CHARS    equ 10
MAX_NAME     equ 12
MAX_PX       equ 60            ; matches tools/fit.py INSERTS["prince"]/c14/C16_PRINCE & 64 px confirm spacing
MIN_ADV      equ 3             ; narrowest glyph in GRID_ASCII (! ' . : ; I i j l)
PENDING_BUF  equ 0x2c          ; $s2 + 0x2c: 10-byte pending ASCII shadow buffer (zeroed at 0x800a7f1c)
HALF_FONT    equ 0x80067058    ; pointer to DATAMAIN.BIN[2]
F_WIDTH      equ 0xc00         ; 97 advances for ASCII 0x20..0x80
NAME_STATE   equ 0x800bb458    ; pointer to name-entry UI state (+0x2c = edit buffer)
GRID_ASCII   equ 0x800a4030    ; 83 ASCII bytes matching TITLE_0007F0
GRID_SJIS    equ 0x800a4084    ; 83 u16 Shift-JIS codes for the hopping sprite

; ---- Preview & name-display format strings enter VWF mode 3 --------------------------------------
.org 0x800a38b4                ; TITLE_0008B4 (8 B): was {delay:01}{half}{kata}
.area 0x800a38bc-., 0
    .byte 0x17, 0x0c, 0x01, 0x00
.endarea

.org 0x800a38bc                ; TITLE_0008BC (8 B): was {page}{delay:00}{c14}
.area 0x800a38c4-., 0
    .byte 0x17, 0x0a, 0x0c, 0x00, 0x14, 0x00
.endarea

; ---- 83 ASCII characters matching TITLE_0007F0 ---------------------------------------------------
.org GRID_ASCII
.area 0x800a4084-., 0
    .ascii "ABCDEFGHIJKLMNOPQRSTUVWXYZ'-abcdefghijklmnopqrstuvwxyz.,0123456789!?&+():;=*#%@$_~\""
    .byte 0
.endarea

; ---- 83 u16 Shift-JIS glyphs for the hopping sprite (matching GRID_ASCII) ------------------------
.org GRID_SJIS
    ; A..O (15)
    .halfword 0x8260, 0x8261, 0x8262, 0x8263, 0x8264, 0x8265, 0x8266, 0x8267
    .halfword 0x8268, 0x8269, 0x826a, 0x826b, 0x826c, 0x826d, 0x826e
    ; P..Z, ', - (13)
    .halfword 0x826f, 0x8270, 0x8271, 0x8272, 0x8273, 0x8274, 0x8275, 0x8276
    .halfword 0x8277, 0x8278, 0x8279, 0x8166, 0x817c
    ; a..o (15)
    .halfword 0x8281, 0x8282, 0x8283, 0x8284, 0x8285, 0x8286, 0x8287, 0x8288
    .halfword 0x8289, 0x828a, 0x828b, 0x828c, 0x828d, 0x828e, 0x828f
    ; p..z, ., , (13)
    .halfword 0x8290, 0x8291, 0x8292, 0x8293, 0x8294, 0x8295, 0x8296, 0x8297
    .halfword 0x8298, 0x8299, 0x829a, 0x8144, 0x8143
    ; 0..9, !, ?, &, + (14)
    .halfword 0x824f, 0x8250, 0x8251, 0x8252, 0x8253, 0x8254, 0x8255, 0x8256
    .halfword 0x8257, 0x8258, 0x8149, 0x8148, 0x8195, 0x817b
    ; (, ), :, ;, =, *, #, %, @, $, _, ~, " (13)
    .halfword 0x8169, 0x816a, 0x8146, 0x8147, 0x8181, 0x8196, 0x8194, 0x8193
    .halfword 0x8197, 0x8190, 0x8151, 0x8160, 0x8168

; ---- Bigger state struct for up to 12 u32 grid indices at $s2 + 0x2c -----------------------------
.org 0x800a7e58
    ori a0, zero, 0x60

; ---- Name-entry init: fill buffer with MAX_CHARS ASCII spaces, copy current name, find cursor ----
.org 0x800a7f34
.area 0x800a7f78-., 0
    li a1, 0x20                    ; fills load delay of v0 (loaded at 0x800a7f30, outside this patch)
    addiu a0, v0, 0x2c
    li a2, MAX_CHARS
@@fill:
    sb a1, 0(a0)
    addiu a2, a2, -1
    bnez a2, @@fill
    addiu a0, a0, 1
    sb zero, 0(a0)
    j 0x800a7f78
    nop

; suffix_trim_loop_a: if s0==0 done, else cursor_x(t4, s0) + t6 <= MAX_PX -> done, else s0 -= 1
suffix_trim_loop:
    beqz s0, suffix_trim_done
    move a0, t4
    jal cursor_x
    move a1, s0
    j suffix_trim_chk
    addu v0, v0, t6
.endarea

; clamp copied length from current_name to MAX_CHARS, then scan backward for last non-space byte
.org 0x800a7f90
.area 0x800a8040-., 0
    move a0, s0
    sltiu t0, v0, MAX_CHARS + 1
    bnez t0, @@ok_len
    move a2, v0
    li a2, MAX_CHARS
@@ok_len:
    addiu a0, a0, 0x2c
    jal 0x80036bcc                 ; memcpy
    move a1, s1
    lui a0, hi(NAME_STATE)
    lw a0, lo(NAME_STATE)(a0)
    nop
    addiu a0, a0, 0x2c
    li t0, MAX_CHARS
@@scan:
    beqz t0, @@found
    addiu t1, t0, -1
    addu t1, a0, t1
    lbu t2, 0(t1)
    nop
    beqz t2, @@scan
    addiu t0, t0, -1
    li t3, 0x20
    beq t2, t3, @@scan
    nop
    addiu t0, t0, 1
@@found:
    sw t0, 0x14(s2)
    move a1, a0                    ; NAME_STATE + 0x2c
    addiu a0, s2, PENDING_BUF      ; $s2 + 0x2c
    jal 0x80036bcc                 ; memcpy
    move a2, t0
    addiu a0, s2, PENDING_BUF
    jal cursor_x
    lw a1, 0x14(s2)
    lui v1, hi(NAME_STATE)
    lw v1, lo(NAME_STATE)(v1)
    nop
    sh v0, 0x1c(v1)
.endarea

; ---- Backspace: replace dead u32/prince+0x20 code with try_add_char_2, update cursor_x --------
.org 0x800a8298
.area 0x800a82d4-., 0
    j 0x800a82d4
    nop

; try_add_char_2: t4 = new_ascii, v0 = cur_px; accept iff cur_px + adv(t4) <= MAX_PX
try_add_char_2:
    lui t0, hi(HALF_FONT)
    lw t0, lo(HALF_FONT)(t0)
    lw t3, 0x14(s2)                ; fills load delay of t0
    addiu t1, t4, -0x20
    addu t1, t0, t1
    lbu t1, F_WIDTH(t1)
    nop
    addu t0, v0, t1
    slti t2, t0, MAX_PX + 1
    beqz t2, reject_add
    addu t3, s2, t3                ; t3 already loaded above
    j 0x800a8390                   ; original SFX + sprite launch
    sb t4, PENDING_BUF(t3)
.endarea

.org 0x800a82d4
.area 0x800a8300-., 0
    lw a1, 0x14(s2)
    jal cursor_x
    addiu a0, s2, PENDING_BUF
    lui v1, hi(NAME_STATE)
    lw v1, lo(NAME_STATE)(v1)
    sra a2, s0, 0x10
    sh v0, 0x1c(v1)
    lhu a1, 8(v1)
.endarea

; ---- Add-char limit (MAX_CHARS & MAX_PX) & hopping sprite target x -------------------------------
.org 0x800a837c
.area 0x800a8390-., 0
    j try_add_char
    nop
reject_add:
    j 0x800a844c
    nop
.endarea

.org 0x800a83c4
.area 0x800a83e8-., 0
    jal cur_x_state
    sw s1, 0x14(sp)                ; target y (original instruction at 0x800a83d4)
    lui v1, hi(NAME_STATE)
    lw v1, lo(NAME_STATE)(v1)
    nop
    lhu v1, 8(v1)
    nop
    addu v1, v1, v0
    addiu v1, v1, 0x42
.endarea

; replace dead s2+0x2c u32 array + prince+0x20 write with try_add_char (checks MAX_CHARS & MAX_PX)
.org 0x800a83f8
.area 0x800a843c-., 0
    j 0x800a843c
    nop

try_add_char:
    lw v0, 0x14(s2)
    lui t1, hi(GRID_ASCII)         ; fills load delay of v0
    slti t0, v0, MAX_CHARS
    beqz t0, reject_add
    lw t0, 0x1c(s2)
    addiu t1, t1, lo(GRID_ASCII)   ; fills load delay of t0
    addu t1, t1, t0
    lbu t4, 0(t1)                  ; new_ascii (preserved across cursor_x)
    move a1, v0
    jal cursor_x
    addiu a0, s2, PENDING_BUF
    j try_add_char_2
    nop
.endarea

; ---- After add/delete: update cursor_x and jump to confirm button ^ (0x54) when full -------------
.org 0x800a844c
.area 0x800a8494-., 0
    lw a1, 0x14(s2)
    jal cursor_x
    addiu a0, s2, PENDING_BUF
    lui v1, hi(NAME_STATE)
    lw v1, lo(NAME_STATE)(v1)
    nop
    sh v0, 0x1c(v1)
    slti t0, v0, MAX_PX - MIN_ADV + 1
    beqz t0, @@jump_ok
    lw v1, 0x14(s2)
    ori v0, zero, MAX_CHARS
    bne v1, v0, @@not_full
    nop
@@jump_ok:
    ori v0, zero, 0x54
    sw v0, 0x1c(s2)
@@not_full:
    j 0x800a8254
    nop
.endarea

; ---- Confirm: trim trailing ASCII spaces (up to MAX_CHARS), clear prince+0x0e (16 B), copy -------
.org 0x800a84b4
.area 0x800a851c-., 0
    lui a0, hi(NAME_STATE)
    lw a0, lo(NAME_STATE)(a0)
    nop
    addiu a0, a0, 0x2c
    li t0, MAX_CHARS
@@trim:
    beqz t0, @@got_len
    addiu t1, t0, -1
    addu t1, a0, t1
    lbu t2, 0(t1)
    nop
    beqz t2, @@trim
    addiu t0, t0, -1
    li t3, 0x20
    beq t2, t3, @@trim
    nop
    addiu t0, t0, 1
@@got_len:
    sw t0, 0x20(s2)
    j 0x800a851c
    nop

suffix_trim_chk:
    slti t2, v0, MAX_PX + 1
    bnez t2, suffix_trim_done
    nop
    j suffix_trim_loop
    addiu s0, s0, -1
suffix_trim_done:
    jr t7
    nop
.endarea

; ---- Hopping sprite lands: write 1-byte ASCII into buf[pos], update cursor_x ---------------------
.org 0x800a79d0
.area 0x800a7a1c-., 0
    ; write ASCII for u16 at 0xe(s0) into buf[pos], update cursor_x in [NAME_STATE+0x1c]
    lhu a0, 0xe(s0)
    jal sjis_to_ascii
    nop
    lw t0, 0x10(s0)
    lui a0, hi(NAME_STATE)
    lw a0, lo(NAME_STATE)(a0)
    nop
    addiu a0, a0, 0x2c
    addu t1, a0, t0
    sb v0, 0(t1)
    jal cursor_x
    addiu a1, t0, 1
    lui a0, hi(NAME_STATE)
    lw a0, lo(NAME_STATE)(a0)
    nop
    sh v0, 0x1c(a0)
.endarea

.org 0x800a7a4c
.area 0x800a7a8c-., 0
    ; sprite already wrote buf[pos] and updated cursor_x above
    jal 0x80028004
    nop
    j 0x800a7a8c
    nop

; cur_x_state(): returns cursor_x($s2+PENDING_BUF, [s2+0x14]); preserves a0 (u16 glyph at 0x800a83c4)
cur_x_state:
    move t4, a0
    move t5, ra
    lw a1, 0x14(s2)
    jal cursor_x
    addiu a0, s2, PENDING_BUF
    move a0, t4
    jr t5
    nop
.endarea

; ---- Backspace sprite: write 1-byte ASCII space ' ' at buf[pos] ----------------------------------
.org 0x800a77d4
.area 0x800a7800-., 0
    addu a0, s0, v0
    li v0, 0x20
    sb v0, 0x2c(a0)
    jal 0x80028004
    nop
.endarea

; ---- Disable old hiragana converters (dead code space holds our helpers!) ------------------------
.org 0x800aad8c
.area 0x800aadf4-., 0
    ; copy prince->name (already in sp+0x10) after the 3-byte "\x17\x0c\x01" prefix in s1
    addiu a0, s1, 3
    jal 0x80036df0                 ; strcpy
    addiu a1, sp, 0x10
    j 0x800aadf4
    nop

; cursor_x(a0 = buf, a1 = count) -> v0 = sum of Helvetica 12 advances for buf[0..count-1]
cursor_x:
    lui t0, hi(HALF_FONT)
    lw t0, lo(HALF_FONT)(t0)
    move v0, zero
    blez a1, @@done
    nop
@@loop:
    lbu t1, 0(a0)
    addiu a0, a0, 1
    beqz t1, @@done
    addiu t1, t1, -0x20
    bltz t1, @@next
    sltiu t2, t1, 0x61
    beqz t2, @@next
    addu t1, t0, t1
    lbu t1, F_WIDTH(t1)
    nop
    addu v0, v0, t1
@@next:
    addiu a1, a1, -1
    bgtz a1, @@loop
    nop
@@done:
    jr ra
    nop
.endarea

.org 0x800aaf48
.area 0x800aafb0-., 0
    ; copy prince->name (already in sp+0x10) after the 3-byte "\x17\x0c\x01" prefix in s1
    addiu a0, s1, 3
    jal 0x80036df0                 ; strcpy
    addiu a1, sp, 0x10
    j 0x800aafb0
    nop

; sjis_to_ascii(a0 = u16 Shift-JIS) -> v0 = matching ASCII byte from GRID_ASCII ('?' if missing)
sjis_to_ascii:
    lui t0, hi(GRID_SJIS)
    addiu t0, t0, lo(GRID_SJIS)
    lui t1, hi(GRID_ASCII)
    addiu t1, t1, lo(GRID_ASCII)
    li t2, 0
@@loop:
    lhu t3, 0(t0)
    addiu t0, t0, 2
    beq t3, a0, @@hit
    addiu t2, t2, 1
    slti t3, t2, 83
    bnez t3, @@loop
    nop
    jr ra
    li v0, 0x3f                    ; '?'
@@hit:
    addu t1, t1, t2
    lbu v0, -1(t1)
    jr ra
    nop
.endarea

; ---- Dead kana lookup (0x800a6e70, 0 live callers) holds suffix_trim_px --------------------------
.org 0x800a6e70
.area 0x800a6e8c-., 0
; suffix_trim_px(a0 = suffix_ptr, t4 = base_ptr, s0 = clamped base_len) -> trims s0 to fit MAX_PX
suffix_trim_px:
    move t7, ra
    jal cursor_x
    li a1, MAX_NAME
    j suffix_trim_loop
    move t6, v0
.endarea

; ---- Confirm-screen prince labels: centre by real pixel width (keep original 72 px window) -------
.org 0x800aafd4
.area 0x800aaff8-., 0
    addiu sp, sp, -0x18
    sw ra, 0x10(sp)
    jal cursor_x
    li a1, MAX_NAME
    srl v0, v0, 1
    lw ra, 0x10(sp)
    nop
    jr ra
    addiu sp, sp, 0x18
.endarea

; ---- Random suffix (0x800ab20c): clamp s0 <= MAX_NAME-suffix_len and pixel width <= MAX_PX -------
.org 0x800ab20c
.area 0x800ab2a0-., 0
    lhu v1, 2(s1)
    sw s2, 0x28(sp)                ; this patch covers the original's saves at 0x800ab210/214
    li s0, 0
    sll v0, v1, 1
    addu v0, v0, v1
    sll v0, v0, 2
    subu v0, v0, v1
    sll v0, v0, 2
    addu a0, s1, v0
    lhu s2, 0x32(a0)
    addiu t4, a0, 0x0e             ; base_ptr (preserved across cursor_x)
    move t0, t4
@@len:
    lbu t1, 0(t0)
    slti t2, s0, MAX_CHARS
    beqz t1, @@done
    sw ra, 0x2c(sp)                ; the other covered save (this delay slot always runs)
    beqz t2, @@done
    addiu t0, t0, 1
    b @@len
    addiu s0, s0, 1
@@done:
    sll t2, s2, 2
    lui at, 0x800b
    addu at, at, t2
    lw a0, 0x6afc(at)              ; suffix_ptr
    li t3, MAX_NAME + 1            ; decrements to MAX_NAME - suffix_len
    move t2, a0
@@slen:
    lbu t1, 0(t2)
    addiu t2, t2, 1
    bnez t1, @@slen
    addiu t3, t3, -1
    slt t1, t3, s0
    beqz t1, @@len_ok
    move t1, s0
    move t1, t3
@@len_ok:
    jal suffix_trim_px
    move s0, t1
.endarea

.close
