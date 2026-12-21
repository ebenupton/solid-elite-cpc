# Disc: DOSCLI's SAVE / LOAD / CAT / DELETE strings handled natively (uPD765), commanders in a reserved area of the disc:
# track 39 sector C1 = directory (32 entries x 16 bytes: flag, 15 name bytes), entry n's data at track 38-n/9, sector C1+n%9.
# zbuf (the sector buffer, 512 bytes) is the frame layer's half-width tables F_HW/F_HW2 (B6 &B604-&B803, fixed data):
# a disc command runs in direct mode, and the first record-mode frame after it (f_enter2, 67_gB6F) forgets them
# (f_hwr = f_hw2r = 0), as the BBC's f_enter does after using them as its buffer.
RTX.append(r'''
zdos:                   ; DE = the command (DOSCLI's string, in fixed RAM: see DOSCLI below)
    DI
    PUSH DE
    CALL zmoton
    LD A,0xC1
    LD (zsec),A
    LD A,39
    CALL zseek          ; (ztrk = 39)
    CALL zrd
    POP HL
    LD A,(HL)
    LD (zcmdl),A
    CP 'C'
    JP Z,zcat
    CALL zname
    CALL zfind          ; Z: HL = the entry, C = its slot
    LD A,(zcmdl)
    JR NZ,zdnew
    CP 'L'
    JR Z,zload
    CP 'S'
    JR Z,zsave2
    LD (HL),0           ; DELETE
    CALL zwr
    JR zdend
zdnew:                  ; no such name
    CP 'L'
    JR Z,zdnf
    CP 'S'
    JR NZ,zdend
    LD HL,zbuf          ; SAVE: the first free entry
    LD BC,0x2000
zsave1:
    LD A,(HL)
    CP 0xAA
    JR NZ,zsave3
    CALL znext
    DJNZ zsave1
    JR zdend            ; full
zsave3:
    PUSH BC
    LD (HL),0xAA
    INC HL
    EX DE,HL
    LD HL,znam
    LD BC,15
    LDIR
    CALL zwr
    POP BC
zsave2:
    LD A,C
    CALL zslotts
    LD HL,0x087E
    LD DE,zbuf
    LD BC,256
    LDIR
    CALL zwr
    JR zdend
zload:
    LD A,C
    CALL zslotts
    CALL zrd
    LD HL,zbuf
    LD DE,0x087E
    LD BC,256
    LDIR
    JR zdend
zdnf:
    CALL zmotoff
    LD B,0
    LD D,0
    EI
    LD HL,zdnfm
    LD (0xFD),HL
    JP LM_2F56          ; (R9) plain: NEWBRK reads the message through (&FD) with its own segment mapped, so zdnfm
                        ; must be in NEWBRK's segment (the plain JP binds them; an @J left it to the layout)
zdend:                  ; (B, C, D, E: DOSCLI's override zeroes them after @C zdos)
    CALL zmotoff
    EI
    RET
zdnfm: DB 214,70,105,108,101,32,110,111,116,32,102,111,117,110,100,0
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
    POP BC
    CALL znext
    DJNZ zcat1
    RET
zname:                  ; znam := the name after ":d." in the command at HL (dir prefix kept), padded with spaces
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
zfind:                  ; -> Z: HL = the entry named znam, C = its slot (NZ: none)
    LD HL,zbuf
    LD BC,0x2000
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
    INC HL
    INC DE
    JR NZ,zfind4
    DJNZ zfind2
zfind4:
    POP HL
    POP BC
    RET Z
zfind3:
    CALL znext
    DJNZ zfind1
    RET                 ; (NZ: znext's INC C)
znext:                  ; the next entry: HL += 16, C = its slot
    LD DE,16
    ADD HL,DE
    INC C
    RET
zslotts:                ; A = slot -> track 38 - A/9, sector C1 + A%9, seek
    LD B,38
zst1:
    SUB 9
    JR C,zst2
    DEC B
    JR zst1
zst2:
    ADD A,0xC1+9
    LD (zsec),A
    LD A,B
    JR zseek
zmoton:
    LD A,1
    CALL zmot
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
    XOR A
zmot:
    LD BC,0xFA7E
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
    CALL zfout          ; (B = &FB)
    LD C,0x7E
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
    CALL zcmdrw         ; (B = &FB: zfout)
    LD HL,zbuf
    LD C,0x7E
zrd1:
    IN A,(C)
    JP P,zrd1
    AND 0x20
    JR Z,zfres
    INC C
    IN A,(C)
    LD (HL),A
    DEC C
    INC HL
    JR zrd1
zfres:                  ; read result bytes (from zrd1 / zwr1 only: BC = &FB7E)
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
zwr:
    LD A,0x45
    CALL zcmdrw
    LD HL,zbuf
    LD C,0x7E
zwr1:
    IN A,(C)
    JP P,zwr1
    AND 0x20
    JR Z,zfres
    INC C
    LD A,(HL)
    OUT (C),A
    DEC C
    INC HL
    JR zwr1
zcb: DB 0,0
ztrk: DB 0,0
zsec: DB 0,2,0,0x2A,0xFF
znam: DS 16
zcmdl: DB 0
zbuf EQU LB6_B604
''')
refs['M'].add(0x22C8)
refs['B6'].add(0xB604)   # (zbuf)
# DOSCLI: the native handler, given the command's address in DE.  (R9) The four command strings (CAT, DELETE, SAVE,
# LOAD: B7c 97A6-97F5, one data chunk) are in fixed RAM, so zdos reads them whatever segment is mapped: their
# address is stored as data (XDATA below), which puts the chunk in fixed RAM (link.py, kzpart).  Was: a copy of the
# string into zcmd (link.py's 80 fixed bytes) by a loop here.
XDATA.append((0xEF20,['zdcmds:',' DW LB7c_97A6'],False))
XASSERT.append('LB7c_97AC==LB7c_97A6+6 && LB7c_97BE==LB7c_97A6+24 && LB7c_97DE==LB7c_97A6+56')
O('B7c',0x98E7,0x993B,'''LD A,0x80
LD (LM_22C8),A
LD D,E
LD E,C
@C zdos
LD BC,0
LD DE,0
SCF                     ; (R6: getzp's exit carry; getzp is gone, 70_cold)
RET''')
O('B7c',0x993B,0x9995)    # DOSNMI, nothing to restore (no caller left: NEWBRK skips it)

# NEWBRK's JMP SVE (2F79). NEWBRK puts S back as SVE_C found it (TXS, zspsave), so the stack's top return is the SVE
# stub's (1F62), in the stub's own segment, called directly; a JMP compiled as a far jump through G<s> pushes zret<this
# segment> and later returned to C040 in NEWBRK's segment, not the stub's: after a disc error (File not found) and the
# menu's exit the game ran on into the title loop (an extra RDKEY; the BBC replay's events mismatched). @JX: no push
O('M',0x2F79,0x2F7C,'''@JX LM_1F5C''')
