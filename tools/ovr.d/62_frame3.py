# Frame layer round 3 (hz).  The T_ trampolines' targets called straight (one far hop, not two): each leaves the
# trampoline's tA (= the routine's A) and &F4 (= GFXBANK) as tback does.
O('B6',0x85EC,0x85EF,_hzT(5,'LB5_B800'))
O('B6',0x861B,0x861E,_hzT(5,'LB5_B869'))
O('B6',0x9490,0x9493,_hzT(7,'LB7_ADA1',False)+'RET\n')
O('B6',0x85C7,0x85CA,_hzT(5,'LB5_9662'))
# BIT tests through zbit, natively (A kept; only N is tested)
refs['B6'].add(0x9855); refs['M'].add(0x229A); refs['M'].add(0x2287)
O('B6',0x9488,0x9490,'LD HL,LM_229A\nBIT 7,(HL)\nRET Z\nCALL LB6_9494\n')
O('B6',0x8C64,0x8C69,'LD HL,LB6_9855\nBIT 7,(HL)\nJP Z,LB6_8C90\n')
O('B6',0xAA10,0xAA15,'LD HL,LM_2287\nBIT 7,(HL)\nJP NZ,LB6_AA1C\n')
