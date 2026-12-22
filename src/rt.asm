; Z80 runtime for the CPC port (hand written)
; The gate array RAM configuration in force (docs/BANKING.md) is the byte at &7FFF of the bank at &4000: &C1 in bank 1,
; &C3 in bank 3 (the last byte of row 31 block 7, link_tail.py), &C4-&C6 in banks 4-6 (ZSTOCK, the stock 6128 layout).
; On the 512K layout (ZSTOCK 0) the segment's page bits are ORed in from zsid (0xFFFF of every segment: 0xC0|page<<3).
; zxs holds the configuration for code in bank 7 / the segment at &C000 with the X in force (&C1 or &C3: bit 1 =
; ACCCON X), zxs+1 holds &7F (LD BC,(zxs): the gate array port and that configuration).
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
; 300Hz, six per frame. The IM 2 vector (zirqj, &3EFF) holds the handler's address; each handler patches its low byte
; with the next one's, so no counting: vsync -> zirq1 -> kz2n2 -> kz2n3 -> kz2n4 -> zirq5 -> kzirqc (looks at PPI
; port B until the vsync one comes). All handlers share one page (asserted).
; The CRTC's address register is shared along the chain (nothing else writes the CRTC but zvideo at boot): the vsync
; handler leaves R12 selected for zirq1's first write, zirq1 leaves R6 selected for zirq5's.
; the three with nothing to do: A kept in the handler's own LD A,n (no flags touched), 16 NOPs
kz2n2:
    LD (kz2a2+1),A
    LD A,LOW kz2n3
    LD (zirqj),A
kz2a2:
    LD A,0
    EI
    RET
kz2n3:
    LD (kz2a3+1),A
    LD A,LOW kz2n4
    LD (zirqj),A
kz2a3:
    LD A,0
    EI
    RET
kz2n4:
    LD (kz2a4+1),A
    LD A,LOW zirq5
    LD (zirqj),A
kz2a4:
    LD A,0
    EI
    RET
; line 14 of the view: section A's limits, next start = dashboard (R13 is always 0)
; (zirq1 and zirq5 use BC only, and nothing that changes flags: the whole vector word is written, its high byte
; being this page's, asserted.  R6 and R7 only have to stay out of rows 0-23: OUT (C),B writes &BD, 61 in their 7 bits)
zirq1:
    PUSH BC
    LD BC,kz2n2
    LD (zirqj),BC
    LD BC,0xBD33
    OUT (C),C           ; R12 (selected by the vsync handler) = &33
    LD BC,0xBC04
    OUT (C),C
    LD BC,0xBD17
    OUT (C),C           ; R4 = 23
    LD BC,0xBC07
    OUT (C),C
    LD B,0xBD
    OUT (C),B           ; R7 = 61: no vsync in this section
    LD BC,0xBC06
    OUT (C),C
    LD B,0xBD
    OUT (C),B           ; R6 = 61: all 24 rows shown; R6 stays selected for zirq5
    POP BC
    EI
    RET
; in the dashboard section: its limits
zirq5:
    PUSH BC
    LD BC,kzirqc
    LD (zirqj),BC
    LD BC,0xBD07
    OUT (C),C           ; R6 (selected by zirq1) = 7
    LD B,0xBC
    OUT (C),C           ; R7
    LD BC,0xBD0A
    OUT (C),C           ; = 10
    LD BC,0xBC04
    OUT (C),C
    LD BC,0xBD0E
    OUT (C),C           ; R4 = 14
    POP BC
    EI
    RET
; kzirqc's interrupt was not the vsync one
kzirqn:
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
; the one exit of the slow paths (the harness keys on zirqr)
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
 ASSERT HIGH(zirq1)==HIGH(kzirqc) && HIGH(zirq5)==HIGH(kzirqc) && HIGH(kz2n2)==HIGH(kzirqc)
 ASSERT HIGH(kz2n3)==HIGH(kzirqc) && HIGH(kz2n4)==HIGH(kzirqc) && LOW(zirq1)!=0
    PUSH AF
    PUSH BC
    LD A,0xF5
    IN A,(0xF5)
    RRA
    JR NC,kzirqn
zirqv:
    LD A,LOW zirq1
    LD (zirqj),A
    LD (0x5C),A         ; the vsync flag WSCAN waits for (any value but 0; &5C is in no compare)
; H_VSYNC (M:2618: the frame flip bookkeeping, then GFRONT bit 0 into ACCCON bit 0) done here with A and C only,
; the same logic as the 40_logic.py override: no segment switch, no register saves
    LD A,(LM_22B8)
    OR A
    JR NZ,kzhvf
kzhv3:
    LD (LM_22BA),A
kzhv0:
    LD A,(LM_22B6)
    RLA
    JR NC,kzhvd
    LD A,(LM_22B7)
    RRA                 ; carry = GFRONT bit 0
    LD A,(zaccv)
    RRA
    RLCA                ; zaccv with bit 0 = carry, carry kept
kzhv9:
    LD (zaccv),A
; the next view's start (R12, latched when this dashboard section ends): the front buffer as just decided (carry), so
; the display changes buffers at the vsync that releases the frame layer's wait (written before the bookkeeping, it
; showed the old front, by then the frame layer's back buffer, for one more frame).  R12 stays selected for zirq1
    SBC A,A
    AND 0x20
    OR 0x10
    LD BC,0xBC0C
    OUT (C),C
    INC B
    OUT (C),A
; SOINT (M:2A24) returns at once while SOFLG+0..2 are all 0.  No test here: NOISE (72_gM.py), having set a channel's
; SOFLG, writes JR kzso over the two POPs (zirqson, one LD (zirqso),HL: no interrupt sees half of it), and kzso puts
; them back once SOINT has left all three 0.  The image starts with the JR (the first vsync settles it)
zirqso:
    JR kzso             ; or POP BC : POP AF
    EI
    RET
zirqson EQU 0x0218
 ASSERT kzso==zirqso+4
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
    LD HL,(LM_2A7A)
    LD A,(LM_2A7A+2)
    OR H
    OR L
    JR NZ,kzso1
    LD HL,0xF1C1        ; POP BC : POP AF
    LD (zirqso),HL
kzso1:
    POP HL
    POP DE
    POP BC
    POP AF
    EI
    RET
kzhvd:                  ; LM_22B6 bit 7 clear (direct mode): GFRONT = 1
    LD A,1
    LD (LM_22B7),A
    LD A,(zaccv)
    OR 1
    SCF
    JR kzhv9
kzhvf:
    LD A,(LM_22BA)
    OR A
    LD A,0
    JR NZ,kzhv3
    LD A,(LM_22B9)
    LD (LM_22B7),A
    XOR A
    LD (LM_22B8),A
    DEC A
    LD (LM_22BA),A
    JR kzhv0

zvideo:
    LD HL,zcrtc
    LD C,0
zvid1:
    LD B,0xBC
    OUT (C),C           ; CRTC register C
    INC B
    LD A,(HL)
    OUT (C),A
    INC HL
    INC C
    LD A,C
    CP 14
    JR NZ,zvid1
    ; HL = zpal. pens 0 black 1 magenta (BBC col 2) 2 cyan (BBC col 1) 3 yellow, hardware colours; border black
    LD BC,0x7F00
zvid2:
    OUT (C),C
    LD A,(HL)
    OUT (C),A
    INC HL
    INC C
    BIT 2,C
    JR Z,zvid2
    LD C,0x10
    OUT (C),C
    LD A,0x54
    OUT (C),A
    RET

zcrtc: DB 63,32,42,0x8E,38,0,24,34,0,7,0,0,0x30,0
zpal: DB 0x54,0x4D,0x53,0x4A
; kzirqc has missed vsync 8 times running (a frame has 6 interrupts, one of them in vsync): the chain has slipped.
; With interrupts off for long (the disc code, zdos, keeps them off for most of a second) it can stop in the
; dashboard setting (R4=14 R7=10: 120-line frames, in which no interrupt ever lands in vsync) or section A's (R7=255,
; no vsync at all) and the game would hang in WSCAN. Back to the boot frame (R4=38 R6=24 R7=34, 312 lines, as zstart):
; an interrupt lands in its vsync and kzirqc goes on as usual
zirqrs:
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
; zddf: bit b: f_discdirty (61_frame2's gz_dd) folded buffer b's old disc into DIRTY outside R_PRDYT..R_PRDYB; that
; buffer's next r_dmb (21_raster2's rzm) checks every row's dirty extent, as the 6502's does, and clears bit b
zddf: DB 0
; zrwst: PC_ROWS' cache is suspended (30_planet's rwsarm patched its entry to rwsstub): f_discs with no disc (gzds9) or
; f_disc2 emptying the old second disc's rows (gzd29) may have emptied rows that f_discspans then keeps
zrwst: DB 0
; ---- ACCCON.  The gate array RAM byte in force is (zsid) | (zxs), zxs = 1 or 3 (bit 1 = ACCCON X)
zacc_tsb:
    PUSH AF
kzatsb:
    LD HL,zaccv
    OR (HL)
    JR kzacs
zacc_sta:
    PUSH AF
    LD HL,zaccv
    JR kzacs
zacc_trb:
    PUSH AF
kzatrb:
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
; (link_tail.py: zacc_set<m>_x / zacc_clr<m>_x, PUSH AF : LD A,m : JR kzatsb / kzatrb)
;@ZACCX
kz2ax:                  ; A = 2: zxs with X flipped (zxs first: an interrupt in between restores the configuration
    XOR (HL)            ; it found at &7FFF, the old X, which the OUT below then changes)
    LD (HL),A
;@ZPATCH (link_tail.py: removed; the zfN<k>/zret<k> thunks need no patching, one copy per screen bank)
 IF ZSTOCK
    LD HL,0x7FFF        ; banks 4-6 at &4000 (C4-C6): X is only recorded (zxs, zaccv); the next switch to bank 7 uses it
    BIT 2,(HL)
    JR NZ,zacc_nc
 ELSE
    LD HL,zsid          ; (512K: the segment's page bits)
    OR (HL)
 ENDIF
    EXX                 ; B' is scratch (far calls/returns leave it 0x7F; interrupts save BC'); C' kept
    LD B,0x7F
    OUT (C),A
    EXX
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
; to4 (M 1F2A: the ROM-bank byte &F4 = 4; A and flags kept) and gmto7x (cold, 72_gM's bank stubs): CALL gmto7x :
; @J t leaves to4 as t's return address and jumps on (a tail call of t that maps &F4 back on the way out). In the
; runtime so that any segment's code can CALL it straight (the stack trick does not survive a far call's frames).
gmto7s:
    SCF
gmto7x:
    LD HL,zto4
    EX (SP),HL
    JP (HL)
zto4:                   ; (R5: &F4 is never read or compared: the store is gone, the call kept for its callers)
    RET
; (R7) gmg6/gmg6a/gmgb (the G_ trampolines' head and gback's copy) gone: 72_gM's callers call F_ directly
; cold UI set-ups with the value inline (hand-written sites: CALL zixc : DB n = LD A,n : LD (XC),A, zicol for COL):
; A = n, flags kept, HL lost.  Plain CALLs (the runtime is always mapped; the byte is read from the caller's segment)
zixc:
    EX (SP),HL
    LD A,(HL)
    INC HL
    EX (SP),HL
    LD (0x10),A
    RET
zicol:
    EX (SP),HL
    LD A,(HL)
    INC HL
    EX (SP),HL
    LD (0x11),A
    RET
; Huffman text streams in bank 1's dashboard rows (link.py SCRH1, link_tail.py).  zh1t: (V) = the address of linear
; offset DE (DE DIV 448 -> block, DE MOD 448 -> byte from &x600); BC kept, A, F, DE, HL lost.
zh1t:
    PUSH BC
    EX DE,HL
    LD DE,448
    LD B,0x46
kzh1t:
    OR A
    SBC HL,DE
    JR C,kzh1u
    LD A,B
    ADD A,8
    LD B,A
    JR kzh1t
kzh1u:
    ADD HL,DE
    LD A,H
    ADD A,B
    LD H,A
    LD (0x3A),HL
    POP BC
    RET
; zh1r: the next stream byte from (V) with bank 1 at &4000 for one LD (interrupts off meanwhile), V stepped (from a
; block's &x7C0 to the next block's &x600), then E = byte*2+1 with carry = its bit 7 (SCF : RL E, the decoders'
; bit buffer).  A, HL, BC, D kept; F = the RL's.
zh1r:
    PUSH HL
    PUSH AF
    PUSH BC
    LD HL,(0x3A)
 IF ZSTOCK
    LD A,(0x7FFF)       ; the configuration in force
    LD C,A
    LD A,0xC1           ; bank 1 at &4000 (and bank 7 at &C000)
 ELSE
    LD A,(zsid)
    LD B,A
    LD A,(0x7FFF)
    OR B
    LD C,A              ; the configuration in force
    LD A,B
    OR 1                ; bank 1 at &4000, the segment kept
 ENDIF
    LD B,0x7F
    DI
    OUT (C),A
    LD E,(HL)
    OUT (C),C
    EI
    INC HL
    LD A,L
    CP 0xC0
    JR NZ,kzh1r
    LD A,H
    OR 0xF8
    INC A
    JR NZ,kzh1r
    LD L,A
    LD A,H
    ADD A,7
    LD H,A
kzh1r:
    LD (0x3A),HL
    POP BC
    POP AF
    POP HL
    SCF
    RL E
    RET
; drop one return address (6502 PLA:PLA), seeing through a far frame
zdrop:
    EX AF,AF'
    POP HL
    EX (SP),HL          ; the return address takes the dropped slot; HL = the dropped address
    LD A,H
    AND 0xC7
    CP 0x47
    JR NZ,kz2dn
    LD A,L              ; (banks 4-6 hold code below row 31 of the same pages: &x7C0 and up only)
    CP 0xC0
    JR NC,kz2dz         ; a row-31 thunk (zret<k>, zc<s>_<k>: link_tail.py): a local-thunk far frame
kz2dn:
    LD A,H
    CP HIGH zfar_ret
    JR Z,kz2dx          ; zfar_ret's page: maybe a global far frame, the slow path
    EX AF,AF'
    RET
kz2dz:                  ; keep the thunk's return, drop the caller's return address under it instead
    EX (SP),HL
    LD (zdr_ret+1),HL   ; SMC: the operand of the JP at zdr_ret
    POP HL
    INC SP
    INC SP
    PUSH HL
    JR zdrop1
kz2dx:
    EX (SP),HL          ; undo: as the old code had it (return address in zdr_ret, HL = dropped)
    LD (zdr_ret+1),HL   ; SMC: the operand of the JP at zdr_ret
    POP HL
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
zdr_ret:
    JP 0                ; operand patched by zdrop
; store A at (HL) in segment zfws (0xC0|k<<3), interrupts off meanwhile
; (zfws: 512K the segment's page bits 0xC0|k<<3, ORed with zxs; ZSTOCK the bank's configuration, &C4-&C6, or 0 for
; bank 7: zxs)
zfw:
    EX AF,AF'
    PUSH BC
 IF ZSTOCK
    LD A,(0x7FFF)
    LD C,A
    LD A,(zfws)
    OR A
    JR NZ,kzfw1
    LD A,(zxs)
kzfw1:
 ELSE
    LD A,(zsid)
    LD B,A
    LD A,(0x7FFF)
    OR B
    LD C,A
    LD A,(zxs)
    LD B,A
    LD A,(zfws)
    OR B
 ENDIF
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
; (data role) the page tables zxc/zxd (512 bytes) are computed: for a screen page h (&40..&7D, a = h - &40) the CPC
; address is &40 + a DIV 8 + (b AND 7) * 8 : (a AND 7) * 32 + b DIV 8 (as the tables gave); &C0..&FF go to the KZSCR
; page; others unchanged
    EX AF,AF'
    LD A,H
    SUB 0x40
    CP 0x3E
    JR NC,kzx_n
    LD H,A              ; HL = a:b (a = page - &40, b = low byte)
    LD A,L
    AND 7
    ADD A,A
    ADD A,A
    ADD A,A
    ADD A,0x40
    LD D,A              ; &40 + (b AND 7) * 8
    SRL H
    RR L
    SRL H
    RR L
    SRL H
    RR L                ; HL = (a:b) >> 3: L = the CPC low byte ((a AND 7) * 32 + b DIV 8), H = a DIV 8
    LD A,H
    ADD A,D
    LD H,A
 IF ZSTOCK
    LD A,(0x7FFF)       ; (step 5) banks 4-6 at &4000 (C4-C6): the screen they reach is bank 3, at &C000
    AND 4
    JR Z,kzx_s
    SET 7,H
kzx_s:
 ENDIF
    LD D,0
    EX AF,AF'
    RET
kzx_n:
    SUB 0x80
    CP 0x40
    JR NC,zxl9          ; not screen, not &C0..&FF: unchanged
    LD H,0xBF            ; KZSCR (link.py: &BF00, asserted in link_tail.py)
zxl9:
    EX AF,AF'
    RET


; dkitq: DOCKIT's Q after TA2 (tools/ovr.d/56_dockit.py): A = Q = floor(SQRT(x^2+y^2+z^2)) of TA2's vector from K3, as
; the BBC's NORM leaves Q (the native NORM keeps its root in D). B = D = 0 on return
dkitq:
    LD A,(0x15)
    SRL A
    LD HL,0x16
    OR (HL)
    ADD A,A
    LD E,A
    LD A,(0x18)
    SRL A
    LD L,0x19
    OR (HL)
    ADD A,A
    LD L,A
    LD H,HIGH(LM_7000)
    LD D,H
    LD A,(DE)
    ADD A,(HL)
    LD C,A
    INC H
    INC H
    LD A,(HL)
    LD L,E
    ADC A,(HL)
    LD B,A
    LD A,(0x1B)
    SRL A
    LD HL,0x1C
    OR (HL)
    ADD A,A
    LD L,A
    LD H,HIGH(LM_7000)
    LD E,A
    LD A,(DE)
    ADD A,C
    LD E,A
    INC H
    INC H
    LD A,(HL)
    ADC A,B
    LD H,A
    LD L,E
    LD DE,1
    LD C,D
dkitq1:
    OR A
    SBC HL,DE
    JR C,dkitq2
    INC C
    INC DE
    INC DE
    JR dkitq1
dkitq2:
    LD A,C
    LD (0x79),A
    LD B,0
    LD D,B
    RET

; zesg: for 60_frame's gzp_e8c (an 8-bit polygon's edge that starts above the window: Y = i0 in E, RZ_T7 &27 = i1),
; before its r7_esgen (LA_8843), which does 16-bit maths: the vertices' high bytes R_PXH (&ED0) and R_PYH (&EF0) must be 0,
; as the BBC has them for an 8-bit polygon, but the native vertex set-up writes only the low bytes. Returns A = i1 (the
; LD A,(&27) it stands for). Here, not in the A window's unit: its size moves kzpart's layout
zesg:
    LD H,0x0E
    LD A,E
    CALL zesg1
zesg1:                  ; R_PXH/R_PYH of vertex A (&D0+A, &F0+A) = 0; A = (&27)
    ADD A,0xD0
    LD L,A
    LD (HL),0
    ADD A,0x20
    LD L,A
    LD (HL),0
    LD A,(0x27)
    RET

zbadcall:
    JR zbadcall
