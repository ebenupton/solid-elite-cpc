# Platform: keyboard (native FILLKL, DKS5) and sound (SN76489 writes -> AY)
# CPC matrix line/bit -> BBC internal key number (0xFF none).
_B={'SHIFT':0,'CTRL':1,'Q':0x10,'3':0x11,'4':0x12,'5':0x13,'F4':0x14,'8':0x15,'F7':0x16,'-':0x17,'^':0x18,'LEFT':0x19,
 'F0':0x20,'W':0x21,'E':0x22,'T':0x23,'7':0x24,'I':0x25,'9':0x26,'0':0x27,'_':0x28,'DOWN':0x29,
 '1':0x30,'2':0x31,'D':0x32,'R':0x33,'6':0x34,'U':0x35,'O':0x36,'P':0x37,'[':0x38,'UP':0x39,
 'CAPS':0x40,'A':0x41,'X':0x42,'F':0x43,'Y':0x44,'J':0x45,'K':0x46,'@':0x47,':':0x48,'RET':0x49,
 'S':0x51,'C':0x52,'G':0x53,'H':0x54,'N':0x55,'L':0x56,';':0x57,']':0x58,'DEL':0x59,
 'TAB':0x60,'Z':0x61,'SPC':0x62,'V':0x63,'B':0x64,'M':0x65,',':0x66,'.':0x67,'/':0x68,'COPY':0x69,
 'ESC':0x70,'F1':0x71,'F2':0x72,'F3':0x73,'F5':0x74,'F6':0x75,'F8':0x76,'F9':0x77,'\\':0x78,'RIGHT':0x79}
_M=[['UP','RIGHT','DOWN','F9','F6','F3','RET','F0'],
    ['LEFT','COPY','F7','F8','F5','F1','F2','F0'],
    [None,'[','RET',']','F4','SHIFT','\\','CTRL'],
    ['^','-','@','P',';',':','/','.'],
    ['0','9','O','I','L','K','M',','],
    ['8','7','U','Y','H','J','N','SPC'],
    ['6','5','R','T','G','F','B','V'],
    ['4','3','E','W','S','D','C','X'],
    ['1','2','ESC','Q','TAB','A','CAPS','Z'],
    [None,None,None,None,None,None,None,'DEL']]
_kt=[(_B[k] if k else 0xFF) for row in _M for k in row]
RTX.append('zkmap: DB '+','.join(str(x) for x in _kt))
# (DKS5's single key test finds the key's first matrix position by a CPIR over zkmap: no inverse table)
assert len(_kt)==80 and _kt.index(0)==21 and _kt.index(1)==23
refs['B4'].add(0xBAC4)
RTX.append(r'''
; read matrix line A (0-9): returns A with bits low = pressed.  Uses BC and AF'. Interrupts off meanwhile (as the
; BBC's DKS5 does SEI): the sound IRQ writes the PSG through port A, and one taken between these OUTs left the PSG
; on another register and port A an output, so the IN read 0 (every key down: s00074, CTRL at ee5's DKS5)
zkline:
    OR 0x40
    EX AF,AF'
    LD A,I
    PUSH AF
    DI
    EX AF,AF'
    LD BC,0xF40E
    OUT (C),C
    LD BC,0xF6C0
    OUT (C),C
    LD C,0
    OUT (C),C
    LD BC,0xF792
    OUT (C),C
    LD B,0xF6
    OUT (C),A
    LD B,0xF4
    IN A,(C)
    LD BC,0xF782
    OUT (C),C
    LD BC,0xF600
    OUT (C),C
    EX AF,AF'
    POP AF
    JP PO,zkline_q
    EI
zkline_q:
    EX AF,AF'
    RET
; DKS5: A = BBC key, returns C = key | 0x80 if down else key
zdks:
    PUSH AF
    AND 127
    CP 2                ; SHIFT (0) and CTRL (1), the keys tested most, at once (zkmap 21, 23)
    JR NC,zdks0
    ADD A,A
    ADD A,21
    JR zdks1
zdks0:
    LD HL,zkmap         ; the key's first matrix position (line*8+bit): a scan of zkmap (was a 128-byte inverse)
    LD BC,80
    CPIR
    JR NZ,zdksn
    LD A,79
    SUB C
zdks1:
    LD L,A
    RRCA
    RRCA
    RRCA
    AND 15
    PUSH HL
    PUSH DE
    CALL zkline
    POP DE
    POP HL
    LD H,A
    LD A,L
    AND 7
    INC A
    LD L,A
    LD A,H
zdks2:
    RRCA
    DEC L
    JR NZ,zdks2
    JR C,zdksn
    POP AF
    OR 0x80
    LD C,A
    LD B,0
    RET
zdksn:
    POP AF
    LD C,A
    LD B,0
    RET
; FILLKL: clear the logger, then set it from the keys down, ascending BBC order is not needed:
; KL = the highest key, each logger key decrements its byte
zfill:
    LD HL,0xC3
    XOR A
    LD (HL),A
    INC L
    LD (HL),A
    INC L
    LD (HL),A
    INC L
    LD (HL),A
    INC L
    LD (HL),A
    INC L
    LD (HL),A
    INC L
    LD (HL),A
    INC L
    LD (HL),A
    INC L
    LD (HL),A
    INC L
    LD (HL),A
    INC L
    LD (HL),A
    INC L
    LD (HL),A
    INC L
    LD (HL),A
    INC L
    LD (HL),A
    INC L
    LD (HL),A
    INC L
    LD (HL),A
    INC L
    LD (HL),A
; fast pass: the ten matrix lines ANDed together with the PSG port held in input mode (interrupts off,
; since the sound IRQ writes the PSG through port A); only if some key is down run the full scan below
    LD A,I
    PUSH AF
    DI
    LD BC,0xF40E
    OUT (C),C
    LD BC,0xF6C0
    OUT (C),C
    LD C,0
    OUT (C),C
    LD BC,0xF792
    OUT (C),C
    LD D,0x40
    LD H,0xF4           ; PPI port A (IN A,(n) puts A on the high address byte)
    DEC B
    OUT (C),D
    INC D
    LD A,H
    IN A,(0x92)
    LD E,A
    OUT (C),D
    INC D
    LD A,H
    IN A,(0x92)
    AND E
    LD E,A
    OUT (C),D
    INC D
    LD A,H
    IN A,(0x92)
    AND E
    LD E,A
    OUT (C),D
    INC D
    LD A,H
    IN A,(0x92)
    AND E
    LD E,A
    OUT (C),D
    INC D
    LD A,H
    IN A,(0x92)
    AND E
    LD E,A
    OUT (C),D
    INC D
    LD A,H
    IN A,(0x92)
    AND E
    LD E,A
    OUT (C),D
    INC D
    LD A,H
    IN A,(0x92)
    AND E
    LD E,A
    OUT (C),D
    INC D
    LD A,H
    IN A,(0x92)
    AND E
    LD E,A
    OUT (C),D
    INC D
    LD A,H
    IN A,(0x92)
    AND E
    LD E,A
    OUT (C),D
    LD A,H
    IN A,(0x92)
    AND E
    LD E,A
    LD BC,0xF782
    OUT (C),C
    LD BC,0xF600
    OUT (C),C
    POP AF
    JP PO,zfillq
    EI
zfillq:
    INC E
    LD D,0              ; line
    JR Z,zfill6
zfill1:
    LD A,D
    PUSH DE
    CALL zkline
    POP DE
    CP 0xFF
    JR Z,zfill5
    LD E,A              ; bits (0 = down)
    LD A,D
    ADD A,A
    ADD A,A
    ADD A,A
    LD HL,zkmap
    ADD A,L
    LD L,A
    JR NC,zfill2
    INC H
zfill2:
    LD B,8
zfill3:
    RRC E
    JR C,zfill4
    LD A,(HL)
    CP 16
    JR C,zfill4
    CP 0xFF
    JR Z,zfill4
    PUSH HL
    PUSH BC
    PUSH DE
    CALL zkey1
    POP DE
    POP BC
    POP HL
zfill4:
    INC HL
    DJNZ zfill3
zfill5:
    INC D
    LD A,D
    CP 10
    JR NZ,zfill1
zfill6:
    LD A,(0xCB)
    CPL
    LD HL,0xCC
    AND (HL)
    LD (HL),A
    LD A,(0xC3)
    LD C,A
    LD B,0
    LD DE,0
    RET
zkey1:                  ; A = key down
    LD HL,0xC3
    CP (HL)
    JR C,zkey2
    LD (HL),A
zkey2:
    LD HL,LB4_BAC4
    LD B,17
    LD E,0xC4
zkey3:
    CP (HL)
    JR Z,zkey4
    INC HL
    INC E
    DJNZ zkey3
    RET
zkey4:
    LD L,E
    LD H,0
    DEC (HL)
    RET
''')
RTX.append(r'''
zsnl: DB 0
zsnvn: DB 0
zsnf: DB 0,0,0,0
zsnr: DB 3,7,14,14
; SN76489 byte in A -> AY registers (A, flags and HL BC DE out: no caller reads A or the flags)
zsn:
    PUSH BC
    PUSH DE
    PUSH HL
    BIT 7,A
    JR Z,zsn_d
    LD (zsnl),A
    LD C,A
    RLCA
    RLCA
    RLCA
    AND 3
    LD E,A              ; channel
    LD A,C
    BIT 4,A
    JR NZ,zsn_v
    LD A,E
    CP 3
    JR Z,zsn_n
    LD HL,zsnf          ; (D = 0: the callers' convention)
    ADD HL,DE
    LD A,C
    AND 15
    LD (HL),A           ; low 4 bits of the period
    JR zsn9
zsn_n:                  ; noise control: rate from the low two bits
    LD A,C
    AND 3
    LD HL,zsnr
    ADD A,L
    LD L,A
    JR NC,zsn_n1
    INC H
zsn_n1:
    LD C,(HL)
    LD A,6
    JR zsn_ay
zsn_v:                  ; volume: 0 loud .. 15 off
    LD A,C
    AND 15
    XOR 15
    LD C,A
    LD A,E
    CP 3
    JR NZ,zsn_v1
    LD A,C              ; noise: on channel C
    LD (zsnvn),A
    LD A,10
    JR zsn_ay
zsn_v1:
    ADD A,8
    JR zsn_ay
zsn_d:                  ; data byte: top six bits of the period of the latched channel
    AND 63
    LD D,A
    LD A,(zsnl)
    RLCA
    RLCA
    RLCA
    AND 3
    CP 3
    JR Z,zsn9
    LD E,A
    LD HL,zsnf
    ADD A,L
    LD L,A
    JR NC,zsn_d1
    INC H
zsn_d1:
    LD L,(HL)           ; the low 4 bits: N = D<<4 | L ; AY period = N/2
    LD A,D
    RRCA
    RRCA
    RRCA
    RRCA
    LD H,A
    AND 15
    LD D,A              ; high part = N>>8
    LD A,H
    AND 0xF0
    OR L
    SRL D
    RRA                 ; /2
    LD C,A
    LD A,E
    ADD A,A
    PUSH DE
    CALL zay
    POP DE
    LD C,D
    LD A,E
    ADD A,A
    INC A
zsn_ay:
    CALL zay
zsn9:
    POP HL
    POP DE
    POP BC
    RET
zay:                    ; AY register A := C
    PUSH BC
    LD B,0xF4
    OUT (C),A
    LD BC,0xF6C0
    OUT (C),C
    LD C,0
    OUT (C),C
    POP BC
    LD A,C
    LD B,0xF4
    OUT (C),A
    LD BC,0xF680
    OUT (C),C
    LD C,0
    OUT (C),C
    RET
''')
OV.pop(('B4',0xBAD5),None); OV.pop(('B4',0xBB4E),None); OV.pop(('M',0x297C),None)
O('B4',0xBAD5,0xBB4C,'JP zfill')     # a plain JP: binds the keyboard RTX code into this unit (same segment, no far hop)
O('B4',0xBB4E,0xBB5F,'@C zdks')
# (a plain CALL, not @C: the interrupt reaches it (SOINT) with the interrupted segment's (zsid) parked in C' (link_tail.py
# _zirqin), and a far call's zfN/zret thunks load BC' with their own config: kzpart keeps zsn in this segment)
O('M',0x297C,0x2992,'JP zsn')        # (SOUS1's exit X = &FF, A = 8: no caller reads them (z80flow): dropped; a tail
                                      # call: the RTS after it (SOUR1, 72_gM) has no other entry and is not emitted)
# Grind6 calls: the dashboard text-row clear (B4 8CD1-8CF2, the 6502's STA (SC),Y loops over BBC &6A08-&6FF7 through
# zxl) straight into the CPC screen: char rows 21-23, columns 1-62 of each of the 8 lines (the BBC skips the first
# column of each even page and the last of each odd one), A = 0 stored.  Leaves X = Y = 0 as the 6502 (R6: not SC =
# &7000: every SC reader sets it first; census: never read);
# carry untouched (INC H steps the line).
# (a counted loop, not 62 stores in line: 3.8 NOPs/iter for 112 bytes; DEC C keeps the carry)
O('B4',0x8CD1,0x8CF2,'LD A,0\nLD H,0x45\nLD B,8\ngclr_ln:\nLD L,0x41\ngclr_sg:\nLD C,62\ngclr_b:\nLD (HL),A\nINC L\nDEC C\nJR NZ,gclr_b\n'
  +'INC L\nJR Z,gclr_nx\nINC L\nJR gclr_sg\ngclr_nx:\n'+'INC H\n'*8+'DEC B\nJR NZ,gclr_ln\nLD E,B')
# Grind6 calls: the hottest compiled LDA #4 : TSB/TRB &FE34 sites in line (x6z ACCINL -> link.py @ACC): the frame's
# back-buffer select (B6 860C) and the text plotter's (M 2B26/2BE3)
ACCINL.update({('B6',0x860C),('M',0x2B26),('M',0x2BE3)})
# Grind6 calls: BIT sites read only for N (BPL/BMI; the Z and V they leave are overwritten before any read on every
# path): TT100's BIT QQ12 (B4 A220; then CMPs, the view keys, LABEL_3's key tests), the text routine's BIT DTW4
# (M 74F0; BMI, else JMP CHPR, which never reads V or Z first; the BMI path tests DTW4 again), BL's BIT FLAG (M 384E)
BITN.update({('B4',0xA220),('M',0x74F0),('M',0x384E)})
# Grind6 calls: WPLS2's JSR H_WPLS2 (B4 9D6A) in line: H_WPLS2 (M 282B) returns with A = QQ11 OR GFORCE when that is
# non-zero, else drops its return address (PLA:PLA: CALL zdrop) and jumps to WP1, as here without the call or the drop
refs['M'].add(0x22BE)
O('B4',0x9D6A,0x9D6D,'''LD A,(0x81)
LD HL,LM_22BE
OR (HL)
@J Z LB4_9DA7''')
# Grind6 calls: r7_pf16's x scan (A 86B7-86F5, the 16-bit polygon path's trivial reject) native: n = min(R_PN,16)
# (R_POLY returns first when R_PN = 0, its only caller), RZ_T0 = OR of each vertex's code (1 left of R_CL, 3 inside
# R_CL..R_CR, 2 right), r7_n stored; X ends &FF; Y kept.  H = &0E, L = R_PXH+X (X < 16, so R_PXL+X = L with bit 4
# clear); B = R_CL, D = R_CR, E = the codes (DE saved).  T0 = 3 goes on in the y scan (LA_86F5).  (R6) RZ_T0 is not
# stored: the y scan (64_gB6A) and R_POLY's caller never read it (census: 0 reads in the gate and the cov sessions).
# (R7) the window as immediates (R_CL = 2, R_CR = 253: R_POLY's only caller is 60_frame's gzp, inside F_FRAME's
# drawing after its window set-up; 64_gB6A's R6 note), so the codes collect in B (0 on entry: gzp's DJNZ leaves it)
# and D E are untouched (no PUSH/POP DE).
O('A',0x86B7,0x86F5,'''LD A,(0x0FC8)
CP 17
JR C,cpf_n
LD A,16
cpf_n:
LD (LA_8575),A
ADD A,0xCF
LD L,A
LD H,0x0E
cpf_x:
LD A,(HL)
OR A
JP M,cpf_lt
JR NZ,cpf_gt
RES 4,L
LD A,(HL)
SET 4,L
CP 2
JR C,cpf_lt
CP 254
JR NC,cpf_gt
SET 0,B
cpf_gt:
SET 1,B
JR cpf_nx
cpf_lt:
SET 0,B
cpf_nx:
DEC L
BIT 4,L
JR NZ,cpf_x
LD C,0xFF
LD A,B
LD B,0
CP 3
JR Z,cpf_ok
XOR A
RET
cpf_ok:''')
