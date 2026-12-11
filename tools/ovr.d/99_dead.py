# Compiled 6502 code with no caller in the port: dropped (an empty override emits nothing but the range's first
# label).  Each range was unreachable in the linked build: no reference to any label in it, no fall-in (the code
# before it ends in an unconditional jump or return), no address taken (LD rr / LOW / HIGH / DW / label
# arithmetic), no computed entry.  A label that something still needs makes link.py fail ('undefined').
# Hand-written dead bodies are deleted where they were defined instead.
# (runs last: an override defined in an earlier file at the same start would otherwise come back)
for _m,_a,_b in (
        ('B6',0x96BB,0x96E8),   # f_bounds, f_nobounds, f_bcol
        ('B5',0xB6C0,0xB800),   # r_bmn, r_crep5, r_cwb5 (r_dstars has it in line), rs_cols
        ('B4',0x9DF0,0x9E15),   # PLS6
        ('B4',0xAB74,0xAB77),   # LL9's JMP PLANET (54_b4y's LL9 head jumps to PLANET itself)
        ('B4',0x9B37,0x9B4A),   # SPS3
        ('M',0x3163,0x316D),    # MAL3s
        ('B7c',0x9995,0x99B7),  # dosmv_C
        ('B4',0xA845,0xA865),   # LL38 (40_logic's and 50_b4's overrides of it gone too)
        ('B5d',0x84EC,0x8507),  # r_dpb, r_dsw
        ('A',0x842A,0x8439),    # r_prz
        ('B7c',0x98CA,0x98E7),  # COLD_C
        ('B7c',0x8067,0x8084),  # S%
        ('M',0x282B,0x2838),    # H_WPLS2
        ('M',0x2738,0x274B),    # G_INIT
        ('M',0x2758,0x2765),    # G_PFHOOK
        ('M',0x239A,0x23A7),    # T_CAPS
        ('M',0x230B,0x2331),    # T_STARERASE, T_DISCROWS (43_logic4's overrides of them gone)
        ('M',0x2097,0x209D),    # STUBS4's first stub
        ('B4',0x9CDC,0x9CE1),   # PLS1's RTS stubs
        ('B4',0x8100,0x8101),   # scr1 (RTS)
        ('B4',0x907C,0x907D),   # ADDK (RTS)
        ('B4',0x9DB2,0x9DB3),   # EDGES (RTS)
        ('B4',0xA2DE,0xA2E0),   # FAROF's head
        ('M',0x2F9F,0x2FA0),    # orange (RTS)
        ('B7',0xA4FF,0xA500),   # pcc9 (RTS)
        # dead once the ranges above went (their only callers were there):
        ('M',0x3F6E,0x3FA6),    # fkdet
        ('M',0x2993,0x29B3),    # SOFLUSH
        ('B4',0xA37F,0xA3AA),   # BEGIN
        ('B4',0x9CEC,0x9CEF),   # PLFL2's RTS stubs
        ('B7c',0x8029,0x8040),  # setzp_C
        ('B5',0x9620,0x9639),   # r_dw
        ('B6',0xB858,0xB8AE),   # F_INIT
        ('B4',0x9553,0x9579),   # BUMP2, REDU2, djd1 (in line in 45_hot's DK152)
        ('M',0x3C6D,0x3C70),
        ('M',0x2F9E,0x2F9F),    # RTS after the empty T1SYNC (nothing reaches it)
        ('M',0x7598,0x7599),    # DA7's EQUB &2C (BIT skip): 72_gM's TT26 jumps to BELL's LM_759B itself
        ('M',0x2BFF,0x2C00),    # RTS after 40_logic's ZES1/ZES2 (which ends in its own jump)    # mlqh (after the dead mlqr; its JMP mu5 was mu5's only outside entry)
        ):
    O(_m,_a,_b)
