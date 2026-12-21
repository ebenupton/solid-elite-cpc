; The disc loader (hand written; tools/mkdsk.py --game assembles it and writes the disc).  RUN"ELITE loads this at
; &9C00 and runs it with the firmware and AMSDOS still in charge.  It reads the game's starting image, all 128K, from
; the disc's files with the firmware's CAS IN calls, each straight to where it belongs:
;   B0.BIN bank 0 &0100-&3FFF      B1.BIN bank 1 (C0, at &4000)   B2.BIN bank 2 &8000-&9BFF
;   B3.BIN bank 3 (at &C000: RAM is written under the ROM)         B4.BIN-B7.BIN banks 4-7 (C4-C7, at &4000)
; The rest belongs to the firmware, AMSDOS and this loader while they run: bank 0 &0000-&00FF and bank 2 &9C00-&BFFF.
; Their bytes (S0.BIN-S6.BIN, bank 2's 9K then bank 0's 256 bytes) go first into the visible part of bank 1 (offsets
; &000-&5FF of its 2K blocks 0-6), which the image holds at zero.  Then, interrupts off, a tail copied to &3D40 (the
; game's stack below zstack, which the game writes before it reads) moves them into place, zeroes bank 1's blocks
; again, stops the drive motor and enters the game as the emulator does: configuration C0, at ENTRY.

CAS_IN_OPEN   EQU 0xBC77
CAS_IN_CLOSE  EQU 0xBC7A
CAS_IN_DIRECT EQU 0xBC83
TXT_OUTPUT    EQU 0xBB5A
KL_INIT_BACK  EQU 0xBCCE
TAILAT        EQU 0x3D40
BUF2K         EQU 0x9E00         ; AMSDOS's 2K buffer (inside the staged range)

    ORG 0x9C00
ldstart:
    LD C,7                   ; RUN" of a binary leaves the cassette in charge: AMSDOS (ROM 7) back, its workspace
    LD DE,0x0040             ; below &AC00, above the 2K buffer
    LD HL,0xABFF
    CALL KL_INIT_BACK
    LD HL,ldfiles
ldnext:
    LD (ldptr),HL
    LD A,(HL)                ; the configuration (0: the end of the table)
    OR A
    JR Z,lddone
    LD B,0x7F
    LD C,A
    OUT (C),C
    INC HL
    LD E,(HL)                ; the address it loads to
    INC HL
    LD D,(HL)
    INC HL
    LD (lddest),DE
    LD B,(HL)                ; the name's length, then the name
    INC HL
    LD DE,BUF2K
    CALL CAS_IN_OPEN
    JR NC,lderr
    LD HL,(lddest)
    CALL CAS_IN_DIRECT
    JR NC,lderr
    CALL CAS_IN_CLOSE
    LD BC,0x7FC0
    OUT (C),C
    LD HL,(ldptr)            ; on to the next entry: 4 bytes, the name, its length at +3
    INC HL
    INC HL
    INC HL
    LD A,(HL)
    INC HL
    ADD A,L
    LD L,A
    ADC A,H
    SUB L
    LD H,A
    JR ldnext

lderr:
    LD BC,0x7FC0
    OUT (C),C
    LD HL,ldmsg
lderr1:
    LD A,(HL)
    OR A
    JR Z,lderr2
    CALL TXT_OUTPUT
    INC HL
    JR lderr1
lderr2:
    JR lderr2

lddone:
    DI
    LD HL,ldtail
    LD DE,TAILAT
    LD BC,ldtailend-ldtail
    LDIR
    JP TAILAT

; ---- runs at TAILAT, interrupts off, the firmware no longer needed
ldtail:
    DISP TAILAT
    LD BC,0x7FC0             ; C0: bank 1 at &4000
    OUT (C),C
    LD DE,0x9C00             ; S0-S5: bank 2 &9C00-&BFFF from blocks 0-5
    LD HL,0x4000
    LD A,6
ldt1:
    LD BC,0x600
    LDIR
    LD BC,0x200
    ADD HL,BC
    DEC A
    JR NZ,ldt1
    LD DE,0                  ; S6: bank 0 &0000-&00FF from block 6 (HL = &7000)
    LD BC,0x100
    LDIR
    LD HL,0x4000             ; blocks 0-6 of bank 1 back to zero
    LD A,7
ldt2:
    LD D,H
    LD E,L
    INC DE
    LD (HL),0
    LD BC,0x5FF
    LDIR
    LD BC,0x201
    ADD HL,BC
    DEC A
    JR NZ,ldt2
    LD BC,0xFA7E             ; drive motor off
    XOR A
    OUT (C),A
    JP ENTRY
    ENT
ldtailend:

ldmsg: DB "Disc error",13,10,0
ldptr: DW 0
lddest: DW 0
; configuration, load address, name length, name
ldfiles:
    DB 0xC0 : DW 0x0100 : DB 6,"B0.BIN"
    DB 0xC0 : DW 0x4000 : DB 6,"B1.BIN"
    DB 0xC0 : DW 0x8000 : DB 6,"B2.BIN"
    DB 0xC0 : DW 0xC000 : DB 6,"B3.BIN"
    DB 0xC4 : DW 0x4000 : DB 6,"B4.BIN"
    DB 0xC5 : DW 0x4000 : DB 6,"B5.BIN"
    DB 0xC6 : DW 0x4000 : DB 6,"B6.BIN"
    DB 0xC7 : DW 0x4000 : DB 6,"B7.BIN"
    DB 0xC0 : DW 0x4000 : DB 6,"S0.BIN"
    DB 0xC0 : DW 0x4800 : DB 6,"S1.BIN"
    DB 0xC0 : DW 0x5000 : DB 6,"S2.BIN"
    DB 0xC0 : DW 0x5800 : DB 6,"S3.BIN"
    DB 0xC0 : DW 0x6000 : DB 6,"S4.BIN"
    DB 0xC0 : DW 0x6800 : DB 6,"S5.BIN"
    DB 0xC0 : DW 0x7000 : DB 6,"S6.BIN"
    DB 0
ldend:
    ASSERT ldend <= BUF2K
    ASSERT ldtailend-ldtail <= 0x3E00-TAILAT
