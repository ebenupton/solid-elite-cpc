# Disc: DOSCLI's SAVE / LOAD / CAT / DELETE strings handled natively (uPD765), commanders in a reserved area of the disc:
# track 39 sector C1 = directory (32 entries x 16 bytes: flag, 15 name bytes), entry n's data at track 38-n/9, sector C1+n%9.
# zbuf (the sector buffer, 512 bytes) is the frame layer's half-width tables F_HW/F_HW2 (B6 &B604-&B803, fixed data):
# a disc command runs in direct mode, and the first record-mode frame after it (f_enter2, 67_gB6F) forgets them
# (f_hwr = f_hw2r = 0), as the BBC's f_enter does after using them as its buffer.
RTX.append(r'''
zdos:
    DI
    CALL zmoton
    LD A,39
    CALL zseek
    LD A,39
    LD (ztrk),A
    LD A,0xC1
    LD (zsec),A
    CALL zrd
    LD A,(zcmd)
    CP 'C'
    JP Z,zcat
    CALL zname
    CALL zfind          ; HL = entry or 0, A = slot
    LD A,(zcmd)
    CP 'S'
    JP Z,zsave
    CP 'L'
    JP Z,zload
    ; DELETE
    LD A,H
    OR L
    JP Z,zdend
    LD (HL),0
    CALL zwr
    JP zdend
zsave:                  ; (zfind's slot is in C as well as A: keep it for zsave2, as zload)
    LD A,H
    OR L
    LD A,C
    JR NZ,zsave2
    ; a free entry
    LD HL,zbuf
    LD B,32
    LD A,0
zsave1:
    LD C,A
    LD A,(HL)
    CP 0xAA
    LD A,C
    JR NZ,zsave3
    LD DE,16
    ADD HL,DE
    INC A
    DJNZ zsave1
    JP zdend            ; full
zsave3:
    LD (zslot),A
    PUSH HL
    LD (HL),0xAA
    INC HL
    EX DE,HL
    LD HL,znam
    LD BC,15
    LDIR
    POP HL
    CALL zwr
    JR zsave4
zsave2:
    LD (zslot),A
zsave4:
    CALL zslotts
    LD HL,0x087E
    LD DE,zbuf
    LD BC,256
    LDIR
    CALL zwr
    JP zdend
zload:                  ; (the slot from C: A = H OR L made every load read slot &E2 OR &7C)
    LD A,H
    OR L
    LD A,C
    JP Z,zdnf
    LD (zslot),A
    CALL zslotts
    CALL zrd
    LD HL,zbuf
    LD DE,0x087E
    LD BC,256
    LDIR
    JP zdend
zcat:
    CALL zmotoff
    EI
    LD HL,zbuf
    LD B,32
zcat1:
    PUSH BC
    PUSH HL
    LD A,(HL)
    CP 0xAA
    JR NZ,zcat4
    INC HL
    LD B,10
zcat2:
    LD A,(HL)
    INC HL
    CP 32
    JR C,zcat3
    PUSH BC
    PUSH HL
    LD BC,0
    LD D,B
    LD E,B
    @C LM_2B19
    POP HL
    POP BC
zcat3:
    DJNZ zcat2
    LD A,13
    LD C,B
    LD D,B
    LD E,B
    @C LM_2B19
zcat4:
    POP HL
    LD DE,16
    ADD HL,DE
    POP BC
    DJNZ zcat1
    RET
zdnf:
    CALL zmotoff
    LD B,0
    LD D,0
    EI
    LD HL,zdnfm
    LD (0xFD),HL
    @J  LM_2F56
zdend:                  ; (B, C, D, E: DOSCLI's override zeroes them after @C zdos)
    CALL zmotoff
    EI
    RET
zdnfm: DB 214,70,105,108,101,32,110,111,116,32,102,111,117,110,100,0
zname:                  ; znam := the name after ":d." (dir prefix kept), padded with spaces
    LD HL,zcmd
zname1:
    LD A,(HL)
    INC HL
    CP '.'
    JR Z,zname2
    CP 13
    JR NZ,zname1
    DEC HL
zname2:
    LD DE,znam
    LD B,15
zname3:
    LD A,(HL)
    CP 33
    JR C,zname4
    LD (DE),A
    INC HL
    INC DE
    DJNZ zname3
    RET
zname4:
    LD A,32
zname5:
    LD (DE),A
    INC DE
    DJNZ zname5
    RET
zfind:                  ; -> HL entry (0 = none), A slot
    LD HL,zbuf
    LD B,32
    LD C,0
zfind1:
    LD A,(HL)
    CP 0xAA
    JR NZ,zfind3
    PUSH BC
    PUSH HL
    INC HL
    LD DE,znam
    LD B,15
zfind2:
    LD A,(DE)
    CP (HL)
    JR NZ,zfind4
    INC HL
    INC DE
    DJNZ zfind2
    POP HL
    POP BC
    LD A,C
    RET
zfind4:
    POP HL
    POP BC
zfind3:
    LD DE,16
    ADD HL,DE
    INC C
    DJNZ zfind1
    LD HL,0
    RET
zslotts:                ; slot -> track, sector, seek
    LD A,(zslot)
    LD B,38
zst1:
    CP 9
    JR C,zst2
    SUB 9
    DEC B
    JR zst1
zst2:
    ADD A,0xC1
    LD (zsec),A
    LD A,B
    LD (ztrk),A
    JP zseek
zmoton:
    LD BC,0xFA7E
    LD A,1
    OUT (C),A
    LD HL,0
zmot1:
    NOP
    NOP
    DEC HL
    LD A,H
    OR L
    JR NZ,zmot1
    RET
zmotoff:
    LD BC,0xFA7E
    XOR A
    OUT (C),A
    RET
zfout:                  ; send A to the FDC
    PUSH AF
    LD BC,0xFB7E
zfout1:
    IN A,(C)
    ADD A,A
    JR NC,zfout1
    ADD A,A
    JR C,zfout1
    POP AF
    INC C
    OUT (C),A
    RET
zfres:                  ; read result bytes
    LD BC,0xFB7E
zfres1:
    IN A,(C)
    CP 0xC0
    JR C,zfres1
    INC C
    IN A,(C)
    DEC C
    NOP
    NOP
    NOP
    IN A,(C)
    AND 0x10
    JR NZ,zfres1
    RET
zseek:
    LD (ztrk),A
    LD A,0x0F
    CALL zfout
    XOR A
    CALL zfout
    LD A,(ztrk)
    CALL zfout
zseek1:
    LD A,8
    CALL zfout
    LD BC,0xFB7E
zseek2:
    IN A,(C)
    CP 0xC0
    JR C,zseek2
    INC C
    IN A,(C)            ; ST0
    LD D,A
    DEC C
zseek3:
    IN A,(C)
    CP 0xC0
    JR C,zseek3
    INC C
    IN A,(C)            ; PCN
    LD A,D
    AND 0x20
    JR Z,zseek1
    RET
zcmdrw:                 ; A = command: the nine-byte read/write command (zcb: ztrk and zsec are its bytes 2 and 4)
    LD HL,zcb
    LD (HL),A
    LD A,(zsec)
    LD (zcb+6),A
    LD E,9
zcmd1:
    LD A,(HL)
    CALL zfout
    INC HL
    DEC E
    JR NZ,zcmd1
    RET
zrd:
    LD A,0x46
    CALL zcmdrw
    LD HL,zbuf
    LD BC,0xFB7E
zrd1:
    IN A,(C)
    JP P,zrd1
    AND 0x20
    JR Z,zrd9
    INC C
    IN A,(C)
    LD (HL),A
    DEC C
    INC HL
    JP zrd1
zrd9:
    JP zfres
zwr:
    LD A,0x45
    CALL zcmdrw
    LD HL,zbuf
    LD BC,0xFB7E
zwr1:
    IN A,(C)
    JP P,zwr1
    AND 0x20
    JR Z,zwr9
    INC C
    LD A,(HL)
    OUT (C),A
    DEC C
    INC HL
    JP zwr1
zwr9:
    JP zfres
zcb: DB 0,0
ztrk: DB 0,0
zsec: DB 0,2,0,0x2A,0xFF
zslot: DB 0
znam: DS 16
zbuf EQU LB6_B604
''')
refs['M'].add(0x22C8)
refs['B6'].add(0xB604)   # (zbuf)
# DOSCLI: copy the command somewhere every segment can see, then the native handler
O('B7c',0x98E7,0x993B,'''LD A,0x80
LD (LM_22C8),A
LD H,E
LD L,C
LD DE,zcmd
zdc1:
LD A,(HL)
LD (DE),A
INC HL
INC DE
CP 13
JR NZ,zdc1
@C zdos
LD BC,0
LD DE,0
RET''')
O('B7c',0x993B,0x9995)    # DOSNMI, nothing to restore (no caller left: NEWBRK skips it)

# NEWBRK's JMP SVE (2F79). NEWBRK puts S back as SVE_C found it (TXS, zspsave), so the stack's top return is the SVE
# stub's (1F62), in the stub's own segment, called directly; a JMP compiled as a far jump through G<s> pushes zret<this
# segment> and later returned to C040 in NEWBRK's segment, not the stub's: after a disc error (File not found) and the
# menu's exit the game ran on into the title loop (an extra RDKEY; the BBC replay's events mismatched). @JX: no push
O('M',0x2F79,0x2F7C,'''@JX LM_1F5C''')
