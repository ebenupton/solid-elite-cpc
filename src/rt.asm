; Z80 runtime for the CPC port (hand written)
; zseg: current C000 page bits (0xC0|page<<3); zscr: 1 or 3 (X bit)
zstart:
    DI
    IM 2
    LD A,HIGH zimtab
    LD I,A
    LD SP,zstack
    LD BC,0x7F00+0x8D      ; mode 1, ROMs off
    OUT (C),C
    LD A,1
    LD (zscr),A
    LD A,0xC0
    LD (zseg),A
    LD B,0
    LD D,0
    CALL zvideo
    EI
    LD BC,0
    LD DE,0
    JP ztt170

zvideo:
    LD HL,zcrtc
    LD E,0
zvid1:
    LD BC,0xBC00
    LD C,E
    OUT (C),C
    LD BC,0xBD00
    LD A,(HL)
    OUT (C),A
    INC HL
    INC E
    LD A,E
    CP 14
    JR NZ,zvid1
    LD E,0
    ; pens: 0 black 1 magenta(BBC col 2) 2 cyan (BBC col1) 3 yellow, hardware colours
    LD BC,0x7F00
    OUT (C),C
    LD A,0x54
    OUT (C),A
    INC C
    OUT (C),C
    LD A,0x4D
    OUT (C),A
    INC C
    OUT (C),C
    LD A,0x53
    OUT (C),A
    INC C
    OUT (C),C
    LD A,0x4A
    OUT (C),A
    LD C,0x10
    OUT (C),C
    LD A,0x54
    OUT (C),A
    RET

zcrtc: DB 63,32,42,0x8E,38,0,24,34,0,7,0,0,0x30,0
; ---- interrupts
zirq:
    PUSH AF
    PUSH BC
    LD B,0xF5
    IN A,(C)
    RRA
    JR C,zirqv
    LD A,(zirqn)
    INC A
    LD (zirqn),A
    CP 1
    JR Z,zirq1
    CP 5
    JR Z,zirq5
zirqx:
    POP BC
    POP AF
    EI
    RET
zirq1:                  ; line 14 of the view: section A's limits, next start = dashboard
    LD BC,0xBC04
    OUT (C),C
    LD BC,0xBD17
    OUT (C),C
    LD BC,0xBC06
    OUT (C),C
    LD BC,0xBD18
    OUT (C),C
    LD BC,0xBC07
    OUT (C),C
    LD BC,0xBDFF
    OUT (C),C
    LD BC,0xBC0C
    OUT (C),C
    LD BC,0xBD33
    OUT (C),C
    LD BC,0xBC0D
    OUT (C),C
    LD BC,0xBD00
    OUT (C),C
    JR zirqx
zirq5:                  ; in the dashboard section: its limits
    LD BC,0xBC04
    OUT (C),C
    LD BC,0xBD0E
    OUT (C),C
    LD BC,0xBC06
    OUT (C),C
    LD BC,0xBD07
    OUT (C),C
    LD BC,0xBC07
    OUT (C),C
    LD BC,0xBD0A
    OUT (C),C
    JR zirqx
zirqv:
    XOR A
    LD (zirqn),A
    LD BC,0xBC0C        ; next view's start: the front buffer
    OUT (C),C
    LD A,(zaccv)
    RRCA
    LD A,0x10
    JR NC,zirqv1
    LD A,0x30
zirqv1:
    LD B,0xBD
    OUT (C),A
    LD BC,0xBC0D
    OUT (C),C
    LD BC,0xBD00
    OUT (C),C
    PUSH DE
    PUSH HL
    EX AF,AF'
    PUSH AF
    EX AF,AF'
    EXX
    PUSH BC
    EXX
    LD B,0
    LD D,0
    LD A,(zvscan1)
    LD (0x5C),A
    CALL zhvsync
    CALL zsoint
zirq9:
    EXX
    POP BC
    EXX
    EX AF,AF'
    POP AF
    EX AF,AF'
    POP HL
    POP DE
    POP BC
    POP AF
    EI
    RET

; ---- ACCCON
zacc_tsb:
    PUSH AF
    LD HL,zaccv
    OR (HL)
    LD (HL),A
    JR zacc_go
zacc_trb:
    PUSH AF
    CPL
    LD HL,zaccv
    AND (HL)
    LD (HL),A
    JR zacc_go
zacc_sta:
    PUSH AF
    LD (zaccv),A
zacc_go:
    PUSH BC
    LD A,(zaccv)
    AND 4
    RRCA
    OR 1
    LD C,A
    LD A,(zscr)
    CP C
    JR Z,zacc_nc
    LD A,C
    LD (zscr),A       ; 1 or 3
    LD A,(zseg)
    CP 0xC0
    JR NZ,zacc_nc
    OR C
    LD BC,0x7F00
    LD C,A
    OUT (C),C
zacc_nc:
    POP BC
    POP AF
    RET

; ---- the screen from code in a window: HL = BBC address (or any other address)
zsb: DB 0
zsr:                    ; read: returns HL pointing at the byte
    PUSH AF
    LD A,H
    SUB 0x40
    CP 0x3E
    JR NC,zsr9
    CALL zxl
    PUSH BC
    LD A,(zscr)
    OR 0xC0
    LD BC,0x7F00
    LD C,A
    DI
    OUT (C),C
    LD A,(HL)
    LD (zsb),A
    LD A,(zseg)
    CALL zgaout
    POP BC
    EI
    LD HL,zsb
zsr9:
    POP AF
    RET
zsw:                    ; write A
    PUSH AF
    LD (zsb),A
    LD A,H
    SUB 0x40
    CP 0x3E
    JR NC,zsw9
    CALL zxl
    PUSH BC
    LD A,(zscr)
    OR 0xC0
    LD BC,0x7F00
    LD C,A
    DI
    OUT (C),C
    LD A,(zsb)
    LD (HL),A
    LD A,(zseg)
    CALL zgaout
    POP BC
    EI
    POP AF
    RET
zsw9:
    POP AF
    LD (HL),A
    RET

; ---- far calls: HL = target, A' etc preserved
zfar_common:           ; A = new seg bits (in shadow AF the caller's A,F)
    EXX
    LD C,A
    LD A,(zseg)
    PUSH AF
    LD A,C
    LD (zseg),A
    EXX
    CALL zgaout
    EX AF,AF'
    CALL zjphl
zfar_ret:
    EX AF,AF'
    POP AF
    LD (zseg),A
    CALL zgaout
    EX AF,AF'
    RET
zjphl:
    JP (HL)
zgaout:                ; A = config: C0 = draw mode (C1/C3 by the X bit); E0+n = image n in window 6; else as given
    CP 0xE0
    JR C,zga0
    CALL zimage
    LD A,0xC6
zga0:
    PUSH BC
    CP 0xC0
    JR NZ,zga1
    LD C,A
    LD A,(zscr)
    OR C
zga1:
    LD BC,0x7F00
    LD C,A
    OUT (C),C
    POP BC
    RET

; BIT helper: HL -> M.  S=bit7 M, PV=bit6 M, Z=(A&M)==0, C kept, A kept
zbit:
    LD L,(HL)
    LD H,A
    PUSH AF
    AND L
    LD A,0
    JR NZ,zbit1
    LD A,0x40
zbit1:
    BIT 7,L
    JR Z,zbit2
    OR 0x80
zbit2:
    BIT 6,L
    JR Z,zbit3
    OR 4
zbit3:
    LD L,A
    POP AF
    LD A,0
    ADC A,A
    OR L
    LD L,A
    PUSH HL
    POP AF
    RET
zclv:
    PUSH AF
    POP HL
    RES 2,L
    PUSH HL
    POP AF
    RET
zoscli:
    RET
; drop one return address (6502 PLA:PLA), seeing through a far frame
zdrop:                  ; drop the nearest real return address, keeping any far frames above it
    EX AF,AF'
    POP HL
    LD (zdr_ret),HL
    LD HL,0
    ADD HL,SP
zdr1:
    LD A,(HL)
    CP LOW zfar_ret
    JR NZ,zdr2
    INC HL
    LD A,(HL)
    DEC HL
    CP HIGH zfar_ret
    JR NZ,zdr2
    INC HL
    INC HL
    INC HL
    INC HL
    JR zdr1
zdr2:                   ; HL = the word to go
    LD (zdr_de),DE
    LD (zdr_bc),BC
    LD B,H
    LD C,L
    LD D,H
    LD E,L
    LD HL,0
    ADD HL,SP
    EX DE,HL            ; DE = SP, HL = word
    OR A
    SBC HL,DE           ; bytes above it
    JR Z,zdr3
    LD D,B
    LD E,C
    INC DE              ; last byte of the word
    PUSH HL
    POP BC
    LD H,D
    LD L,E
    DEC HL
    DEC HL
    LDDR
zdr3:
    POP HL
    LD BC,(zdr_bc)
    LD DE,(zdr_de)
    EX AF,AF'
    LD HL,(zdr_ret)
    JP (HL)
zdr_de: DW 0
zdr_bc: DW 0
zdr_ret: DW 0
; window 6's disc images: A = E0+n.  Image n: tracks ZIMGT+4n.. (9 sectors a track), 32 sectors
zimage:
    PUSH AF
    PUSH HL
    AND 7
    LD HL,zimg
    CP 4
    JR NZ,zimgx
    LD A,(HL)           ; the block both images share: either will do
    CP 2
    JR C,zimg9
    XOR A
zimgx:
    CP (HL)
    JR Z,zimg9
    LD (HL),A
    PUSH BC
    PUSH DE
    ADD A,A
    ADD A,A             ; four tracks each
    ADD A,ZIMGT
    LD (zitrk),A
    LD A,I
    PUSH AF
    DI
    LD BC,0x7FC6
    OUT (C),C
zimg0:
    LD A,(zfast)
    OR A
    JR NZ,zimg7
    CALL zmoton
    LD HL,0x4000
    LD A,4
    LD (zicnt),A
zimg1:
    PUSH HL
    LD A,(zitrk)
    CALL zseek
    POP HL
    LD A,0xC1
    LD (zsec),A
zimg2:
    CALL zrdhl
    LD A,(zsec)
    INC A
    LD (zsec),A
    CP 0xC9
    JR NZ,zimg2
    LD A,(zitrk)
    INC A
    LD (zitrk),A
    LD A,(zicnt)
    DEC A
    LD (zicnt),A
    JR NZ,zimg1
    CALL zmotoff
zimg7:
    POP AF
    JP PO,zimg8
    EI
zimg8:
    POP DE
    POP BC
zimg9:
    POP HL
    POP AF
    RET
zitrk: DB 0
zfast: DB 0
zicnt: DB 0
zimg: DB 0
zfw:                   ; store A at (HL) in seg zfws
    EX AF,AF'
    DI
    LD A,(zfws)
    CALL zgaout
    EX AF,AF'
    LD (HL),A
    EX AF,AF'
    LD A,(zseg)
    CALL zgaout
    EI
    EX AF,AF'
    RET
; BBC screen address in HL -> CPC address in HL (all other addresses unchanged)
zxl:
    PUSH AF
    PUSH DE
    LD D,HIGH zxc
    LD E,H
    INC D
    LD A,(DE)
    DEC D
    OR A
    JR Z,zxl9
    LD H,A
    LD A,L
    AND 7
    RLCA
    RLCA
    RLCA
    ADD A,H
    LD H,A
    LD A,L
    RRCA
    RRCA
    RRCA
    AND 31
    LD L,A
    LD A,(DE)
    ADD A,L
    LD L,A
zxl9:
    POP DE
    POP AF
    RET

; the span store: HL = run entry (L = 3*(c0-1)), (&14) = plant (3*(c1-1)), A = colour, E = row
zrun:
    PUSH AF
    PUSH BC
    PUSH DE
    LD B,A
    LD C,L              ; off
    LD D,HIGH zrl
    LD A,(DE)
    LD L,A
    INC D
    LD A,(DE)
    LD H,A              ; row base (CPC)
    LD E,1              ; c
    LD A,C
zrun1:
    CP 3
    JR C,zrun2
    SUB 3
    INC E
    JR zrun1
zrun2:
    LD A,L
    ADD A,E
    LD L,A
    LD A,(0x14)
    LD D,A              ; plant
zrun3:
    LD A,C
    CP D
    JR Z,zrun9
    CP 189
    JR NC,zrun9
    LD (HL),B
    INC L
    ADD A,3
    LD C,A
    JR zrun3
zrun9:
    POP DE
    POP BC
    POP AF
    RET
zirqn: DB 100
zbadcall:
    JR zbadcall

; ---- uPD765 core
zmoton:
    LD BC,0xFA7E
    LD A,1
    OUT (C),A
    LD HL,0x7000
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
zcmdrw:                 ; A = command: the eight-byte read/write command
    CALL zfout
    XOR A
    CALL zfout
    LD A,(ztrk)
    CALL zfout
    XOR A
    CALL zfout
    LD A,(zsec)
    CALL zfout
    LD A,2
    CALL zfout
    LD A,(zsec)
    CALL zfout
    LD A,0x2A
    CALL zfout
    LD A,0xFF
    JP zfout
zrd:
    LD HL,zbuf
zrdhl:
    LD A,0x46
    PUSH HL
    CALL zcmdrw
    POP HL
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
ztrk: DB 0
zsec: DB 0
