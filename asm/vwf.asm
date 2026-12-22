; Proportional English text for SLPS_008.58 (docs/re/text.md section 5).
; Adds width mode 3 (control code 0x17). In mode 3:
;   0x20..0x80  proportional glyph from the font appended to DATAMAIN.BIN[2]
;   0x81..0x83  two-byte Shift-JIS, drawn from the 12x12 font
;               (second byte below 0x40: one of 189 more dictionary entries)
;   0x84..0xff  dictionary entry (text appended after the font)
; All other modes draw exactly what the original did, through the same blitter.
; Everything lives in the space of the routines it replaces.

.psx
.open EXE_IN, EXE_OUT, 0x8000F800

YIELD        equ 0x8001ecd8
FULL_GLYPH   equ 0x8002560c
HALF_GLYPH   equ 0x800256f4
BLIT         equ 0x80025bc4   ; (ctx, pixels, width/4, height/4)
UPLOAD_ALLOC equ 0x80026080
SET_MODE     equ 0x800273a8
NEWLINE      equ 0x800273c4
TYPE_DELAY   equ 0x80027440
PUSH_STR     equ 0x80028124
RESET_STR    equ 0x800280cc
LOOP         equ 0x80028a94

BANK         equ 0x80066b2d
MODE         equ 0x80066b2e
SHADOW       equ 0x80066b4f
STR_DEPTH    equ 0x80066b50
STR_STACK    equ 0x80077cbc
HALF_FONT    equ 0x80067058   ; pointer to DATAMAIN.BIN[2]

; appended to DATAMAIN.BIN[2] by tools/font.py
F_WIDTH      equ 0xc00        ; 97 advances, padded to 100
F_GLYPH      equ 0xc64        ; 97 glyphs, 12 big-endian rows
F_DICT       equ 0x157c       ; 316 u16 offsets from F_DICT, then the strings

; ---- control codes -------------------------------------------------------------------------------
.org 0x80010ac0 + (0x0a - 1) * 4
    .word on_page
.org 0x80010ac0 + (0x0d - 1) * 4
    .word on_newline
.org 0x80010ac0 + (0x17 - 1) * 4
    .word on_vwf

; ---- unpadded numbers inside English text stay proportional --------------------------------------
.org 0x800282a4
    jal int_mode

; ---- waits inside a string: other tasks may draw text meanwhile ----------------------------------
.org 0x80027468
    jal text_yield
.org 0x80027e38
    jal text_yield

; ---- sub-string handlers: keep mode 3 when an English line inserts plain ASCII -------------------
.org 0x800286c0                    ; {str}
    j sub_enter_str
.org 0x800286d8                    ; {c14}
    j sub_enter
.org 0x800286f8                    ; {prince}
    j sub_enter
.org 0x8002871c                    ; {c16}
    j sub_enter

; ---- string loop ---------------------------------------------------------------------------------
.org 0x80028a88
    jal str_start
.org LOOP
    j str_char
    lbu a1, (s0)
.org 0x80028bf0
    j str_end
    lw ra, 0x18(sp)

; ==================================================================================================
.org 0x80027604                    ; was: draw 12x12 glyph (ctx, sjis)
.area 0x80027910-., 0
draw_full:
    addiu sp, sp, -0x18
    sw ra, 0x10(sp)
    sw a0, 0x14(sp)
    jal FULL_GLYPH
    andi a0, a1, 0xffff
    beqz v0, @@none
    move a1, v0
    lw a0, 0x14(sp)
    li a2, 1
    jal draw
    li a3, 12
@@none:
    lw ra, 0x10(sp)
    nop
    jr ra
    addiu sp, sp, 0x18

; draw(a0 ctx, a1 glyph, a2 format, a3 advance)
; format 0: byte rows, 1: the 12x12 font (left bytes, then right nibbles), 2: big-endian halfword rows
; Composes 4-pixel columns, 13 rows each (28 bytes apart), and uploads them one by one.
draw:
    addiu sp, sp, -0x38
    sw ra, 0x34(sp)
    sw s7, 0x30(sp)
    sw s6, 0x2c(sp)
    sw s5, 0x28(sp)
    sw s4, 0x24(sp)
    sw s3, 0x20(sp)
    sw s2, 0x1c(sp)
    sw s1, 0x18(sp)
    sw s0, 0x14(sp)
    move s0, a0
    move s1, a1
    move s2, a2
    move s3, a3
    ; s4 = pixels already used in the column under the cursor
    lui s7, hi(state)
    addiu s7, s7, lo(state)
    lw v0, 0(s7)
    lhu v1, 4(s7)
    bne v0, s0, @@fresh
    lhu a0, 4(s0)                  ; cursor x, y in 4-pixel units
    nop
    bne a0, v1, @@fresh
    nop
    lbu s4, 6(s7)
    b @@have_sub
    nop
@@fresh:
    move s4, zero
@@have_sub:
    addu v0, s4, s3
    addiu v0, v0, 3
    srl s5, v0, 2                  ; columns touched
    lh v1, 0xa(s0)
    lbu a0, 4(s0)
    subu v1, v1, s5
    slt v1, v1, a0
    beqz v1, @@fits
    nop
    jal NEWLINE
    move a0, s0
    move s4, zero
    addiu v0, s3, 3
    srl s5, v0, 2
@@fits:
    sll a0, s5, 5
    sll v0, s5, 2
    jal UPLOAD_ALLOC
    subu a0, a0, v0
    move s6, v0
    ; colours as four pixels
    lbu t8, 0x11(s0)
    lui t9, hi(SHADOW)
    lbu t9, lo(SHADOW)(t9)
    li v0, 0x1111
    multu t8, v0
    mflo t8
    nop
    nop
    multu t9, v0
    mflo t9
    lui t7, hi(spread)
    addiu t7, t7, lo(spread)
    li v0, 0xffff
    srlv v0, v0, s3
    nor t6, v0, zero               ; pixels inside the advance
    move t0, zero                  ; row
    move t1, zero                  ; previous row's bits
@@row:
    move a0, zero
    slti v0, t0, 12
    beqz v0, @@got_row
    li v1, 1
    beqz s2, @@bytes
    lbu a0, 0(s1)
    beq s2, v1, @@packed
    lbu a1, 1(s1)
    addiu s1, s1, 2
    sll a0, a0, 8
    b @@got_row
    or a0, a0, a1
@@bytes:
    addiu s1, s1, 1
    b @@got_row
    sll a0, a0, 8
@@packed:
    srl v0, t0, 1                  ; 12 bytes: left 8 pixels; 6 bytes: right 4 pixels, two rows each
    subu v1, s1, t0
    addu v1, v1, v0
    lbu a1, 12(v1)
    sll a0, a0, 8
    addiu s1, s1, 1
    andi v0, t0, 1
    beqz v0, @@even
    nop
    sll a1, a1, 4
@@even:
    andi a1, a1, 0xf0
    or a0, a0, a1
@@got_row:
    srl a1, t1, 1                  ; shadow: the row above, one pixel to the right
    and a1, a1, t6
    move t1, a0
    sll a0, a0, 16
    srlv a0, a0, s4
    sll a1, a1, 16
    srlv a1, a1, s4
    sll v0, t0, 1
    addu t2, s6, v0                ; output
    addu t3, s7, v0                ; carried column
    beqz s4, @@no_carry
    move t4, zero
    lhu t4, 8(t3)
@@no_carry:
    move t5, s5
@@column:
    srl v0, a0, 28
    sll v0, v0, 1
    addu v0, v0, t7
    lhu v0, 0(v0)
    srl v1, a1, 28
    sll v1, v1, 1
    addu v1, v1, t7
    lhu v1, 0(v1)
    and a2, v0, t8
    or t4, t4, a2
    nor v0, v0, zero
    and v1, v1, v0
    and v1, v1, t9
    or t4, t4, v1
    sh t4, 0(t2)
    sll a0, a0, 4
    sll a1, a1, 4
    move t4, zero
    addiu t5, t5, -1
    bnez t5, @@column
    addiu t2, t2, 28
    addiu t0, t0, 1
    slti v0, t0, 13
    bnez v0, @@row
    nop
    j draw_upload
    addu s4, s4, s3                ; pen position after this glyph
.endarea

; ==================================================================================================
.org 0x80027944                    ; was: draw 8x12 glyph (ctx, code)
.area 0x80027c0c-., 0
draw_half:
    addiu sp, sp, -0x18
    sw ra, 0x10(sp)
    sw a0, 0x14(sp)
    andi a0, a1, 0xffff
    li v0, 0x8394
    beq a0, v0, @@known
    li v1, 0xff
    move v1, a0
@@known:
    sltiu v0, v1, 0x100
    beqz v0, @@none
    move a0, v1
    lui a1, hi(BANK)
    jal HALF_GLYPH
    lbu a1, lo(BANK)(a1)
    lw a0, 0x14(sp)
    move a1, v0
    move a2, zero
    jal draw
    li a3, 8
@@none:
    lw ra, 0x10(sp)
    nop
    jr ra
    addiu sp, sp, 0x18

draw_upload:
    move s2, s5
@@column:
    move a0, s0
    move a1, s6
    li a2, 1
    jal BLIT
    li a3, 3
    lbu v0, 4(s0)
    addiu s2, s2, -1
    addiu v0, v0, 1
    sb v0, 4(s0)
    bnez s2, @@column
    addiu s6, s6, 28
    andi s4, s4, 3
    beqz s4, @@save
    addiu v0, v0, -1
    sb v0, 4(s0)                   ; the last column still has room
    move t0, s7
    addiu t1, s6, -28
    addiu t2, t1, 26
@@copy:
    lhu v0, 0(t1)
    addiu t1, t1, 2
    sh v0, 8(t0)
    bne t1, t2, @@copy
    addiu t0, t0, 2
@@save:
    lhu v0, 4(s0)
    sw s0, 0(s7)
    sh v0, 4(s7)
    sb s4, 6(s7)
    lw ra, 0x34(sp)
    lw s7, 0x30(sp)
    lw s6, 0x2c(sp)
    lw s5, 0x28(sp)
    lw s4, 0x24(sp)
    lw s3, 0x20(sp)
    lw s2, 0x1c(sp)
    lw s1, 0x18(sp)
    lw s0, 0x14(sp)
    jr ra
    addiu sp, sp, 0x38

; ---- string loop: s0 = text, s1 = ctx, a1 = byte (loaded in the delay slot of the jump here) -----
str_char:
    lui v1, hi(MODE)
    lbu v1, lo(MODE)(v1)
    li v0, 3
    bne v1, v0, @@original
    sltiu v0, a1, 0x20
    beqz v0, @@vwf
    nop
@@original:
    j LOOP + 8
    li v0, 0x60
@@vwf:
    addiu s0, s0, 1
    lui t0, hi(HALF_FONT)
    lw t0, lo(HALF_FONT)(t0)
    sltiu v0, a1, 0x81
    beqz v0, @@not_ascii
    sltiu v0, a1, 0x84
    addiu a1, a1, -0x20
    addu v0, t0, a1
    lbu a3, F_WIDTH(v0)
    sll v0, a1, 1
    addu v0, v0, a1
    sll v0, v0, 3
    addu a1, t0, v0
    addiu a1, a1, F_GLYPH
    li a2, 2
@@draw:
    jal draw
    move a0, s1
    ; English has about twice the letters: apply the typing delay to every other one
    lui v1, hi(state + 7)
    lbu v0, lo(state + 7)(v1)
    nop
    xori v0, v0, 1
    beqz v0, @@next
    sb v0, lo(state + 7)(v1)
    jal TYPE_DELAY
    move a0, s1
@@next:
    j LOOP
    nop
@@not_ascii:
    beqz v0, @@dictionary
    lbu v0, 0(s0)
    addiu s0, s0, 1
    sltiu v1, v0, 0x40             ; no Shift-JIS trail byte: 0x81..0x83, n = entry 124 + 64 * lead + n
    bnez v1, @@extended
    sll a0, a1, 8
    jal FULL_GLYPH
    or a0, a0, v0
    beqz v0, @@next
    move a1, v0
    li a2, 1
    b @@draw
    li a3, 12
@@extended:
    addiu a1, a1, -0x81
    sll a1, a1, 6
    addu a1, a1, v0
    addiu a1, a1, 0x84 + 124
@@dictionary:
    addiu t0, t0, F_DICT
    addiu a1, a1, -0x84
    sll a1, a1, 1
    addu a1, a1, t0
    lhu a1, 0(a1)
    move a0, s0
    jal PUSH_STR
    addu s0, a1, t0
    j LOOP
    nop
.endarea

; ==================================================================================================
.org 0x800257d8                    ; was: 1bpp glyph expanders, only used by the two routines above
.area 0x80025aa8-., 0
on_vwf:
    li v0, 3
    lui at, hi(MODE)
    sb v0, lo(MODE)(at)
    j 0x8002874c
    move v0, s1
on_page:
    lui at, hi(state)
    j 0x80028550
    sw zero, lo(state)(at)
on_newline:
    lui at, hi(state)
    j 0x80028540
    sw zero, lo(state)(at)

str_start:
    lui at, hi(state)
    j RESET_STR
    sw zero, lo(state)(at)

; Leave the cursor after the last partly used column.
str_end:
    sw zero, 0xe4(gp)
    lui t0, hi(state)
    addiu t0, t0, lo(state)
    lw v0, 0(t0)
    lhu v1, 4(t0)
    bne v0, s1, @@done
    lhu a0, 4(s1)
    lbu v0, 6(t0)
    bne a0, v1, @@done
    nop
    beqz v0, @@done
    addiu a0, a0, 1
    sb a0, 4(s1)
@@done:
    j 0x80028bf8
    sw zero, 0(t0)

; a3 = pad character of the number just formatted (0x0b: none)
int_mode:
    lui v0, hi(MODE)
    lbu v0, lo(MODE)(v0)
    li v1, 0x0b
    bne a3, v1, @@fixed
    li v1, 3
    beq v0, v1, @@keep
    nop
@@fixed:
    j SET_MODE
    nop
@@keep:
    jr ra
    nop

; The game's text state is global. Another task that draws while this one waits would switch this
; string back to Japanese mode, so keep it on this task's stack, with three nested strings: a whole
; string from the font file (en.spill), an item name in it, a dictionary entry in that.
text_yield:
    addiu sp, sp, -0x60
    sw ra, 0x5c(sp)
    lui t0, hi(state)
    addiu t0, t0, lo(state)
    addiu t1, sp, 0x10
    addiu t2, t0, 36
@@save:
    lw v0, 0(t0)
    addiu t0, t0, 4
    sw v0, 0(t1)
    bne t0, t2, @@save
    addiu t1, t1, 4
    lui t0, hi(BANK)
    lhu v0, lo(BANK - 1)(t0)
    lbu v1, lo(MODE)(t0)
    lw a0, lo(STR_DEPTH)(t0)
    sh v0, 0x34(sp)
    sb v1, 0x36(sp)
    sw a0, 0x38(sp)
    lui t0, hi(STR_STACK)
    lw v0, lo(STR_STACK)(t0)
    lw v1, lo(STR_STACK + 4)(t0)
    lw a0, lo(STR_STACK + 8)(t0)
    lw a1, lo(STR_STACK + 12)(t0)
    lw a2, lo(STR_STACK + 16)(t0)
    lw a3, lo(STR_STACK + 20)(t0)
    sw v0, 0x3c(sp)
    sw v1, 0x40(sp)
    sw a0, 0x44(sp)
    sw a2, 0x4c(sp)
    sw a3, 0x50(sp)
    jal YIELD
    sw a1, 0x48(sp)
    lui t0, hi(STR_STACK)
    lw a2, 0x4c(sp)
    lw a3, 0x50(sp)
    lw v0, 0x3c(sp)
    lw v1, 0x40(sp)
    lw a0, 0x44(sp)
    lw a1, 0x48(sp)
    sw v0, lo(STR_STACK)(t0)
    sw v1, lo(STR_STACK + 4)(t0)
    sw a0, lo(STR_STACK + 8)(t0)
    sw a1, lo(STR_STACK + 12)(t0)
    sw a2, lo(STR_STACK + 16)(t0)
    sw a3, lo(STR_STACK + 20)(t0)
    lui t0, hi(BANK)
    lhu v0, 0x34(sp)
    lbu v1, 0x36(sp)
    lw a0, 0x38(sp)
    sh v0, lo(BANK - 1)(t0)
    sb v1, lo(MODE)(t0)
    sw a0, lo(STR_DEPTH)(t0)
    lui t0, hi(state)
    addiu t0, t0, lo(state)
    addiu t1, sp, 0x10
    addiu t2, t0, 36
@@restore:
    lw v0, 0(t1)
    addiu t1, t1, 4
    sw v0, 0(t0)
    addiu t0, t0, 4
    bne t0, t2, @@restore
    nop
    lw ra, 0x5c(sp)
    nop
    jr ra
    addiu sp, sp, 0x60

; Keep mode 3 when a mode-3 caller enters a sub-string starting with 0x17 or plain ASCII (0x20..0x7f).
; Mode-2 callers (scoreboard numbers) and >= 0x80 / other control codes (old JP saves) stay in mode 2.
sub_enter:
    move v0, s1
sub_enter_str:
    beqz v0, @@done
    lui t0, hi(STR_DEPTH)
    lw t0, lo(STR_DEPTH)(t0)
    nop
    blez t0, @@done
    addiu t0, t0, -1
    sll t0, t0, 3
    lui t1, hi(STR_STACK)
    addiu t1, t1, lo(STR_STACK)
    addu t0, t0, t1
    lbu t1, 6(t0)
    li t2, 3
    bne t1, t2, @@done
    lbu t1, 0(v0)
    li t2, 0x17
    beq t1, t2, @@vwf
    sltiu t2, t1, 0x20
    bnez t2, @@done
    sltiu t2, t1, 0x80
    beqz t2, @@done
    nop
@@vwf:
    li t1, 3
    lui t0, hi(MODE)
    sb t1, lo(MODE)(t0)
@@done:
    j 0x8002874c
    nop

.align 4
; +0 ctx, +4 cursor x, +5 cursor y, +6 pixels used in the column at x, +7 typing toggle,
; +8 that column's 13 rows
state:
    .fill 36, 0
; four 1bpp pixels (leftmost = bit 3) to a 4bpp mask
spread:
    .halfword 0x0000, 0xf000, 0x0f00, 0xff00, 0x00f0, 0xf0f0, 0x0ff0, 0xfff0
    .halfword 0x000f, 0xf00f, 0x0f0f, 0xff0f, 0x00ff, 0xf0ff, 0x0fff, 0xffff
.endarea

; Heap base: the English GMAIN.BIN ends past the original 0x80102000, and heap writes clobbered its last strings.
; Must match HEAP_BASE in tools/insert.py.
.org 0x8001e064                    ; heap init
    lui a0, 0x8010
    ori a0, a0, 0x5000
.org 0x8001e884                    ; heap reset
    lui v0, 0x8010
    ori v0, v0, 0x5000

.close
