# Frame layer round 3 (hz).  The T_ trampolines' targets called straight (one far hop, not two): each leaves the
# trampoline's tA (= the routine's A) and &F4 (= GFXBANK) as tback does.
refs['M'].add(0x22A4)
def _hzT(bank,target,save=True):
    t=('LD (LM_22A4),A\n' if save else '')+f'LD A,{bank}\nLD (0xF4),A\n'+('LD A,(LM_22A4)\n' if save else '')
    return t+f'@C {target}\nLD (LM_22A4),A\nLD A,6\nLD (0xF4),A\nLD A,(LM_22A4)\nINC A\nDEC A\n'
O('B6',0x85EC,0x85EF,_hzT(5,'LB5_B800'))
O('B6',0x861B,0x861E,_hzT(5,'LB5_B869'))
O('B6',0x9490,0x9493,_hzT(7,'LB7_ADA1',False)+'RET\n')
