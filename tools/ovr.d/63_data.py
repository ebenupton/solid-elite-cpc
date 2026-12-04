# Data space (fit to a stock 6128): tables the port no longer needs, or reads in a cheaper form.

# ylookup (B4 &8000, 256 bytes of fixed RAM: &40 + 2*(y DIV 8)) read only by HL5 and PIXEL (cold: hyperspace
# lines and dots): computed in line instead.  Both sites go on to ASL A before any carry test, so the carry that
# AND / ADD clear is dead; S,Z come from A as the 6502's LDA sets them.
O('B4',0x886D,0x8870,'''LD A,E
RRCA
RRCA
AND 0x3E
ADD A,0x40''')
O('B4',0x895E,0x8961,'''LD A,E
RRCA
RRCA
AND 0x3E
ADD A,0x40''')
O('B4',0x8000,0x8100)       # the table itself (a BBC data item is emitted whether or not anything reads it)

# r_xo and r_jm (B5 &9C00-&9DFF, the BBC rasteriser's edge-offset and run-entry tables): the port's native
# rasteriser reads neither (no reference in the linked build, no read in the gate or the cov sessions); r_lm and
# r_rm, after them, stay page aligned.
O('B5',0x9C00,0x9E00)

# LL21T (B4 &AA74, 256 bytes: 256*A/197, LL9's orientation scaling): the native LL9 does not read it; its only
# user was LL21I, which builds it and which nothing calls.  Both go.
O('B4',0xAA61,0xAB74)

# The lighting ramps LT_P0..LT_P8 (B6 &A848-&AA87, 9 x 64) and their pointers LT_RL/LT_RH (&A7F2-&A803): f_col's
# ramps 0-8 come from gzct (60_frame), which _gzct builds from these bytes at link time; nothing reads them at run
# time (no reference but LT_RL/RH's own, no read in the gate or the cov sessions).  LT_HL0..3 (&A804) and LT_FIX
# (&AA88) stay.
O('B6',0xA7F2,0xA804)
O('B6',0xA848,0xAA88)

