"""config -- the assumptions the analysis cannot derive (each one is reported in the outputs).

POINTER_HINTS: (origin region, register pair, label, lo offset, hi offset): inside instructions whose
origin is the override starting at map:addr, when the forward pass cannot bound the pair, it is
assumed to lie in [label+lo, label+hi].  Used for loops whose pointer moves with a separate counter
(the analysis is not relational).
"""
POINTER_HINTS = [
    # SOINT (40_logic.py, the interrupt's sound tick): IX walks the three channel records from
    # LM_2A85+2 down to LM_2A85, E counting 2..0
    (('M', 0x2A24), 'IX', 'LM_2A85', 0, 2),
]
