; Z80 runtime for the CPC port (hand written)
; The gate array RAM configuration in force is (zsid) | (zxs): zsid (0xFFFF) holds 0xC0|page<<3 in every segment
; (link_tail.py), zxs the low config bits (1 or 3, bit 1 = ACCCON X).  Nothing stores the configuration itself.
zstart:
    DI
    IM 2
    LD A,HIGH zimtab
    LD I,A
    LD SP,zstack
    LD BC,0x7F00+0x8D      ; mode 1, ROMs off
    OUT (C),C
    LD B,0
    LD D,0
    CALL zvideo
    EI
    LD BC,0
    LD DE,0
    JP ztt170

; ---- interrupts
; 300Hz, six per frame. zirq (at 0x3F3F, the IM 2 target) is JP <handler>; each handler patches the low byte
; of that JP (zirqj) with the next one's, so no counting: vsync -> zirq1 -> kz2n2 -> kz2n3 -> kz2n4 -> zirq5 ->
; kzirqc (looks at PPI port B until the vsync one comes). All handlers share one page (asserted).
kz2n2:
    PUSH AF
    LD A,LOW kz2n3
    LD (zirqj),A
    POP AF
    EI
    RET
kz2n3:
    PUSH AF
    LD A,LOW kz2n4
    LD (zirqj),A
    POP AF
    EI
    RET
kz2n4:
    PUSH AF
    LD A,LOW zirq5
kz2nx:
    LD (zirqj),A
; the one exit of every interrupt (the harness keys on zirqr)
zirqx:
    POP AF
    EI
zirqr:
    RET
; miss counter = how far before kzirqc zirqj points (k misses so far: entry kzirqc-k runs k NOPs first),
; so finding vsync (zirqv) needs no counter reset: it just points zirqj at zirq1
    NOP
    NOP
    NOP
    NOP
    NOP
    NOP
    NOP
kzirqc:
 ASSERT HIGH(kzirqc-7)==HIGH(kzirqc)
    PUSH AF
    PUSH BC
    LD A,0xF5
    IN A,(0xF5)
    RRA
    JR C,zirqv
    LD A,(zirqj)        ; not the vsync one yet: look again next time (one entry earlier),
    DEC A               ; unless the chain has lost its frame (8 misses: zirqrs)
    CP LOW(kzirqc-7)
    JR NC,kzirqm
    LD A,LOW kzirqc
    LD (zirqj),A
    JP zirqrs
kzirqm:
    LD (zirqj),A
    POP BC
    JR zirqx
; line 14 of the view: section A's limits, next start = dashboard (R13 is always 0)
zirq1:
    PUSH AF
    LD A,LOW kz2n2
    LD (zirqj),A
    PUSH BC
    LD BC,0xBC04
    OUT (C),C
    INC B
    LD A,0x17
    OUT (C),A
    DEC B
    INC C
    INC C
    OUT (C),C
    INC B
    INC A
    OUT (C),A
    DEC B
    INC C
    OUT (C),C
    LD BC,0xBDFF
    OUT (C),C
    LD BC,0xBC0C
    OUT (C),C
    LD BC,0xBD33
    OUT (C),C
    POP BC
    POP AF
    EI
    RET
; in the dashboard section: its limits
zirq5:
    PUSH AF
    LD A,LOW kzirqc
    LD (zirqj),A
    PUSH BC
    LD BC,0xBC04
    OUT (C),C
    LD BC,0xBD0E
    OUT (C),C
    LD BC,0xBC06
    OUT (C),C
    INC B
    INC C
    OUT (C),C
    DEC B
    OUT (C),C
    LD BC,0xBD0A
    OUT (C),C
    POP BC
    POP AF
    EI
    RET
zirqv:
    LD A,LOW zirq1
    LD (zirqj),A
    LD BC,0xBC0C        ; next view's start: the front buffer
    OUT (C),C
    LD A,(zaccv)
    RRCA
    SBC A,A
    AND 0x20
    OR 0x10
zirqv1:
    INC B
    OUT (C),A
 ASSERT HIGH(kz2n2)==HIGH(zirqv1)
    LD A,(zvscan1)
    LD (0x5C),A
; H_VSYNC (M:2618: the frame flip bookkeeping, then GFRONT bit 0 into ACCCON bit 0) done here with A and C only,
; the same logic as the 40_logic.py override: no segment switch, no register saves
    LD A,(LM_2289)
    OR A
    JR NZ,kzhvf
kzhv3:
    LD (LM_228B),A
kzhv0:
    LD A,(LM_2287)
    OR A
    JP M,kzhv1
    LD A,1
    LD (LM_2288),A
    LD A,(zaccv)
    OR 1
    JR kzhv9
kzhvf:
    LD A,(LM_228B)
    OR A
    LD A,0
    JR NZ,kzhv3
    LD A,(LM_228A)
    LD (LM_2288),A
    XOR A
    LD (LM_2289),A
    DEC A
    LD (LM_228B),A
    JR kzhv0
kzhv1:
    LD A,(LM_2288)
    AND 1
    LD C,A
    LD A,(zaccv)
    AND 0xFE
    OR C
kzhv9:
    LD (zaccv),A
; SOINT (M:2A24) returns at once while SOFLG+0..2 are all 0: only then the full save and the segment's code
    LD A,(LM_2A85)
    LD C,A
    LD A,(LM_2A85+1)
    OR C
    LD C,A
    LD A,(LM_2A85+2)
    OR C
    JR NZ,kzso
    POP BC
    POP AF
    EI
    RET
kzso:
    PUSH DE
    PUSH HL
    EX AF,AF'
    PUSH AF
    EX AF,AF'
    EXX
    PUSH BC
    EXX
    LD D,0
    CALL zirqcall       ; zsoint with its segment mapped (made by link_tail.py)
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
; kzirqc has missed vsync 8 times running (a frame has 6 interrupts, one of them in vsync): the chain has slipped.
; With interrupts off for long (the disc code, zdos, keeps them off for most of a second) it can stop in the
; dashboard setting (R4=14 R7=10: 120-line frames, in which no interrupt ever lands in vsync) or section A's (R7=255,
; no vsync at all) and the game would hang in WSCAN. Back to the boot frame (R4=38 R6=24 R7=34, 312 lines, as zstart):
; an interrupt lands in its vsync and kzirqc goes on as usual
zirqrs:
    XOR A
    LD (zirqm),A
    LD BC,0xBC04
    OUT (C),C
    LD BC,0xBD26
    OUT (C),C
    LD BC,0xBC06
    OUT (C),C
    LD BC,0xBD18
    OUT (C),C
    LD BC,0xBC07
    OUT (C),C
    LD BC,0xBD22
    OUT (C),C
    POP BC
    JP zirqx
zirqm: DB 0
; ---- ACCCON.  The gate array RAM byte in force is (zsid) | (zxs), zxs = 1 or 3 (bit 1 = ACCCON X)
zacc_tsb:
    PUSH AF
    LD HL,zaccv
    OR (HL)
    JR kzacs
zacc_sta:
    PUSH AF
    LD HL,zaccv
    JR kzacs
zacc_trb:
    PUSH AF
    CPL
    LD HL,zaccv
    AND (HL)
kzacs:
    LD (HL),A
; A = the new ACCCON, HL = zaccv: only a change of X (bit 2; zxs bit 1) touches the gate array
zacc_go:
    RRCA
    INC HL              ; HL = zxs (link_tail.py defines zxs as the byte right after zaccv)
    XOR (HL)
    AND 2
    JR NZ,kz2ax
zacc_nc:
    POP AF
    RET
kz2ax:                  ; A = 2: zxs with X flipped. zxs first: an interrupt in between maps (zsid)|(zxs),
    XOR (HL)            ; the new X early, which the OUT below repeats
    LD (HL),A
    LD L,A
    OR zhotbits
    LD (zrethot+2),A    ; the hot zret's SMC config byte
    LD A,(zsid)
    OR L
    EXX                 ; B' is scratch (far calls/returns leave it 0x7F; interrupts save BC'); C' kept
    LD B,0x7F
    OUT (C),A
    EXX
    POP AF
    RET

; BIT helper: HL -> M.  S=bit7 M, PV=bit6 M, Z=(A&M)==0, C kept, A kept
; branch tree on carry, Z and bit 6; each leaf builds F = M7<<7 | Z<<6 | M6<<2 | C with LD A,2F' : RRA
; (carry = M7 from ADD A,A). D is not touched (0 at every boundary, as before).
zbit:
    LD L,(HL)
    LD H,A
    JR C,kzbc
    AND L
    LD A,L
    JR NZ,kzbn0
    ADD A,A             ; carry = bit 7 of M, S = bit 6 of M
    JP M,kzbv0
    LD A,0x80
    RRA
    LD L,A
    PUSH HL
    POP AF
    RET
kzbv0:
    LD A,0x88
    RRA
    LD L,A
    PUSH HL
    POP AF
    RET
kzbn0:
    ADD A,A
    JP M,kzbw0
    LD A,0x00
    RRA
    LD L,A
    PUSH HL
    POP AF
    RET
kzbw0:
    LD A,0x08
    RRA
    LD L,A
    PUSH HL
    POP AF
    RET
kzbc:
    AND L
    LD A,L
    JR NZ,kzbn1
    ADD A,A
    JP M,kzbv1
    LD A,0x82
    RRA
    LD L,A
    PUSH HL
    POP AF
    RET
kzbv1:
    LD A,0x8A
    RRA
    LD L,A
    PUSH HL
    POP AF
    RET
kzbn1:
    ADD A,A
    JP M,kzbw1
    LD A,0x02
    RRA
    LD L,A
    PUSH HL
    POP AF
    RET
kzbw1:
    LD A,0x0A
    RRA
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
    EX (SP),HL          ; the return address takes the dropped slot; HL = the dropped address
    LD A,H
    AND 0xFD
    CP HIGH(zfar_ret & 0xFDFF)
    JR Z,kz2dx          ; page of zfar_ret or of the zret<k> thunks: maybe a far frame, the slow path
    EX AF,AF'
    RET
    ASSERT HIGH(zret0 & 0xFDFF)==HIGH(zfar_ret & 0xFDFF)
kz2dx:
    EX (SP),HL          ; undo: as the old code had it (return address in zdr_ret, HL = dropped)
    LD (zdr_ret+1),HL   ; SMC: the operand of the JP at zdr_ret
    POP HL
    LD A,H
    CP HIGH zfar_ret
    JR NZ,kz2dq
    LD A,L
    CP LOW zfar_ret
    JR Z,kz2do
kz2dr:                  ; a local-thunk far frame: just the return into zret<k>
    LD A,H
kz2dq:                  ; from zdrop with A = H already
    CP HIGH zret0
    JR NZ,zdrop1
    LD A,L
    SUB LOW zret0
    CP zretn*zrets
    JR NC,zdrop1
    INC SP
    INC SP              ; the caller's return address goes
    PUSH HL
    JR zdrop1
kz2do:
    POP HL              ; saved seg word
    INC SP
    INC SP              ; the caller's return address goes
    PUSH HL
    LD HL,zfar_ret
    PUSH HL
zdrop1:
    EX AF,AF'
zdr_ret:
    JP 0                ; operand patched by zdrop
; store A at (HL) in segment zfws (0xC0|k<<3), interrupts off meanwhile
zfw:
    EX AF,AF'
    PUSH BC
    LD A,(zxs)
    LD B,A
    LD A,(zsid)
    OR B
    LD C,A
    LD A,(zfws)
    OR B
    LD B,0x7F
    DI
    OUT (C),A
    EX AF,AF'
    LD (HL),A
    EX AF,AF'
    OUT (C),C
    EI
    POP BC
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
    RRCA
    RRCA
    RRCA
    LD L,A              ; L = BBC low byte rotated right 3
    AND 31
    ADD A,H
    LD H,A              ; CPC low byte, for now
    LD A,L
    AND 0xE0            ; (b&7)<<5
    RRCA
    RRCA                ; (b&7)<<3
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
zbadcall:
    JR zbadcall
