# Frame layer round 3 (hz).  The T_ trampolines' targets called straight (one far hop, not two): each leaves the
# trampoline's tA (= the routine's A) and &F4 (= GFXBANK) as tback does.
# T_STARERASE, T_STARPLOT, T_SETBUF: their (native) targets never read &F4 or tA, and A and the flags are dead
# after them (f_discs, f_gz's LD A and f_text1 load A first): only the trampoline's leftovers are made
def _hzL(target): return f'@C {target}\nLD (LM_22A4),A\nLD A,6\nLD (0xF4),A\n'
O('B6',0x85EC,0x85EF,_hzL('LB5_B800'))
O('B6',0x861B,0x861E,_hzL('LB5_B869'))
O('B6',0x9490,0x9493,_hzT(7,'LB7_ADA1',False)+'RET\n')
O('B6',0x85C7,0x85CA,_hzT(5,'LB5_9662'))
# BIT tests through zbit, natively (A kept; only N is tested)
refs['B6'].add(0x9855); refs['M'].add(0x229A); refs['M'].add(0x2287)
O('B6',0x9488,0x9490,'LD HL,LM_229A\nBIT 7,(HL)\nRET Z\nCALL LB6_9494\n')
O('B6',0x8C64,0x8C69,'LD HL,LB6_9855\nBIT 7,(HL)\nJP Z,LB6_8C90\n')
O('B6',0xAA10,0xAA15,'LD HL,LM_2287\nBIT 7,(HL)\nJP NZ,LB6_AA1C\n')
# T_KFRAME's usual exit (no space station: SSPR = 0, KMODE clear) at F_FRAME's call
O('B6',0x85C1,0x85C4,'''LD (LM_22A4),A
LD A,(0x0850)
OR A
JR NZ,hzkf_s
LD A,(LM_229C)
OR A
JP P,hzkf_9
hzkf_s:
LD A,(LM_22A4)
@C LM_24A5
hzkf_9:
''')

# ---- hframe (M &27BB-&27C6): PHP PHA PHX PHY / JSR G_FRAME / PLY PLX PLA PLP / RTS.  B = D = 0 at the
# boundary, so saving BC/DE whole restores X, Y (and B = D = 0) exactly; A and F come back from one AF push.
O('M',0x27BB,0x27C7,'''PUSH AF
PUSH BC
PUSH DE
@C LM_2655
POP DE
POP BC
POP AF
RET''')
