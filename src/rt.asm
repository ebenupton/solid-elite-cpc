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
; 300Hz: count them; only the 6th after a vsync one reads PPI port B
zirq:
    PUSH AF
    LD A,(zirqn)
    INC A
    LD (zirqn),A
    CP 5
    JR Z,zirq5
    JR NC,kzirqv
    DEC A
    JR Z,zirq1
; the one exit of every interrupt (the harness keys on zirqr)
zirqx:
    POP AF
    EI
zirqr:
    RET
kzirqv:
    PUSH BC
    LD B,0xF5
    IN A,(C)
    RRA
    JR C,zirqv
    LD A,5              ; not the vsync one yet: look again next time
    LD (zirqn),A
    POP BC
    JR zirqx
; line 14 of the view: section A's limits, next start = dashboard
zirq1:
    PUSH BC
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
    POP BC
    JR zirqx
; in the dashboard section: its limits
zirq5:
    PUSH BC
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
    POP BC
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
    JP zirqx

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
    LD C,A
    LD A,(zseg)
    OR C
    LD BC,0x7F00
    LD C,A
    OUT (C),C
zacc_nc:
    POP BC
    POP AF
    RET

; ---- far calls: HL = target, A' etc preserved
; A = new seg bits (in shadow AF the caller's A,F)
zfar_common:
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
; A = seg bits
zgaout:
    PUSH BC
    LD C,A
    LD A,(zscr)
    OR C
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
zdrop:
    EX AF,AF'
    POP HL
    LD (zdr_ret),HL
    POP HL
    LD A,H
    CP HIGH zfar_ret
    JR NZ,zdrop1
    LD A,L
    CP LOW zfar_ret
    JR NZ,zdrop1
    POP HL              ; saved seg word
    INC SP
    INC SP              ; the caller's return address goes
    PUSH HL
    LD HL,zfar_ret
    PUSH HL
zdrop1:
    EX AF,AF'
    LD HL,(zdr_ret)
    JP (HL)
zdr_ret: DW 0
; store A at (HL) in seg zfws
zfw:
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
; BBC screen address in HL -> CPC address in HL; BBC HAZEL &C000-&D9FF -> the HZ copy; others unchanged.
; Keeps A, F (in AF': callers never hold AF' across a call), BC, E; D = 0 on entry and exit.
zxl:
    EX AF,AF'
    LD A,L
    LD L,H
    LD H,HIGH zxd
    LD D,(HL)           ; CPC high base for this BBC page, 0 = not screen
    DEC H               ; zxc: low base (screen) or relocated page (HAZEL) or 0
    INC D
    DEC D
    JR Z,kzx_n
    LD H,(HL)
    LD L,A
    RRCA
    RRCA
    RRCA
    AND 31
    ADD A,H
    LD H,A              ; CPC low byte, for now
    LD A,L
    AND 7
    RLCA
    RLCA
    RLCA
    ADD A,D
    LD L,H
    LD H,A
    LD D,0
    EX AF,AF'
    RET
kzx_n:
    LD D,(HL)
    INC D
    DEC D
    JR NZ,kzx_hz
    LD H,L
    LD L,A
    EX AF,AF'
    RET
kzx_hz:
    LD H,D
    LD L,A
    LD D,0
zxl9:
    EX AF,AF'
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
