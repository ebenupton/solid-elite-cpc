; ---- far calls: zfarS<k> (made by link_tail.py) pushes the caller's (zsid), maps segment k, CALLs (HL) via
; zjphl and comes back to zfar_ret.  A, F, BC, DE kept; AF', BC' and HL lost.
zfar_call:
    CALL zjphl
zfar_ret:
    EX AF,AF'
    POP AF
    LD HL,zxs
    OR (HL)             ; the caller's segment, the screen bit as it is now
    EXX
    LD B,0x7F
    OUT (C),A
    EXX
    EX AF,AF'
    RET
zjphl:
    JP (HL)

