# Frame layer round 3 (hz).  The T_ trampolines' targets called straight (one far hop, not two): each leaves the
# trampoline's tA (= the routine's A) and &F4 (= GFXBANK) as tback does.
# T_STARERASE, T_STARPLOT, T_SETBUF: their (native) targets never read &F4 or tA, and A and the flags are dead
# after them (f_discs, f_gz's LD A and f_text1 load A first): only the trampoline's leftovers are made
# Grind4: &F4 is read only by TTX66M and the glue hooks (never inside the frame, never by interrupts or the CPC
# runtime) and gback rewrites it at the frame's end; tA (&22D3) is always written before it is read: inside the
# frame neither needs the trampolines' writes.  A B7 callee may leave &F4 = 7: that too is dead.
def _hzL(target): return f'@C {target}\n'
O('B6',0x860F,0x8612,_hzL('LB5_B800'))
O('B6',0x863E,0x8641,_hzL('LB5_B866'))
O('B6',0x85EA,0x85ED,'@C LB5_9660\n')
# BIT tests through zbit, natively (A kept; only N is tested)
refs['B6'].add(0x9A5B); refs['M'].add(0x22B6)
O('B6',0x8E6E,0x8E73,'LD HL,LB6_9A5B\nBIT 7,(HL)\nJP Z,LB6_8E9A\n')
O('B6',0xAC04,0xAC09,'LD HL,LM_22B6\nBIT 7,(HL)\nJP NZ,LB6_AC10\n')
# T_KFRAME's usual exit (no space station: SSPR = 0, KMODE clear) at F_FRAME's call
O('B6',0x85E4,0x85E7,'''LD L,A
LD A,(0x0850)
OR A
JR NZ,hzkf_s
LD A,(LM_22CB)
OR A
JP P,hzkf_9
hzkf_s:
LD A,L
@C LM_24D4
hzkf_9:
''')

# ---- hframe (M &27BB-&27C6): PHP PHA PHX PHY / JSR G_FRAME / PLY PLX PLA PLP / RTS.  B = D = 0 at the
# boundary, so saving BC/DE whole restores X, Y (and B = D = 0) exactly; A and F come back from one AF push.
O('M',0x27E7,0x27F3,'''PUSH AF
PUSH BC
PUSH DE
@C LM_2684
POP DE
POP BC
POP AF
RET''')
# F_FRAME (B6 &85C6-&85E4): f_enter2 unless GMODE bit 7, f_bufpatch, A = F_BACK
# (raster R8) not the clip window (R_CL..R_CB = 2, 253, 1, 191 at &0A-&0D): every frame reader of it reads the
# constants as immediates now (raster R5-R7, cold R7: the discs, R_POLY, the stars, the text overlay, r7_pf16,
# R_DISCROWS), and the CPC's F_PDOT, R_DOT and lines read none of &0A-&0D.  Census (scratch cpce ZPF, every access by
# PC in and out of F_FRAME's window, with reads-before-write after the window): in the window nothing but these two
# stores touched &0A-&0D; after it, the game wrote each byte before reading it (SC/SCH, P/Q: its scratch).
# (parity) f_bufpatch (38 NOPs a frame) is not called here: its two operands (f_wcov's, this buffer's dirty pages)
# are read by gz_mdy and f_flt's flare alone, on rare paths (f_text1's and f_sight1's marks, the sun's flare), which
# call it themselves (60_frame LB6_9368, 61_frame2 LB6_95BE and LB6_B37B); C = F_BACK as it left it.
refs['B6'].add(0xACF0); refs['B6'].add(0x8837); refs['M'].add(0x22B6)
O('B6',0x85C6,0x85E4,'''LD A,(LM_22B6)
OR A
JP M,hzff5
XOR A
CALL LB6_ACF0
hzff5:
LD A,(LB6_8000)
LD C,A
''')
# Grind5: F_FRAME's tail (B6 &873E-&875D): TRB &FE34, GPEND = F_BACK, F_BACK EOR 1, GFLIP = &FF; the System VIA
# writes (A = 2, &82) are no-ops on the CPC and the flags are dead (f_reset's LDA follows)
refs['M'].add(0x22B9); refs['M'].add(0x22B8)
O('B6',0x873E,0x875D,'''@ACC clr 4 K
LD A,(LB6_8000)
LD (LM_22B9),A
XOR 1
LD (LB6_8000),A
LD A,255
LD (LM_22B8),A
''')
