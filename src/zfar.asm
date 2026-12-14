; ---- far calls: zfarS<k> (made by link_tail.py) pushes the caller's configuration (rt.asm: &7FFF, 512K with the
; segment's page bits), maps segment k, CALLs (HL) via zjphl and comes back to zfar_ret.  A, F, BC, DE kept; AF', BC'
; and HL lost.
zfar_call:
    CALL zjphl
zfar_ret:
    EX AF,AF'
    POP AF
 IF ZSTOCK
    BIT 2,A             ; banks 4-6 (C4-C6): as it was; else bank 7 with the X in force now
    JR NZ,kzfr1
    LD A,(zxs)
kzfr1:
 ELSE
    AND 0xF8
    LD HL,zxs
    OR (HL)             ; the caller's segment, the screen bit as it is now
 ENDIF
    EXX
    LD B,0x7F
    OUT (C),A
    EXX
    EX AF,AF'
    RET
zjphl:
    JP (HL)

