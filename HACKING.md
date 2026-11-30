# Solid Elite for the CPC 6128: how the port works, for anyone optimising it

Goal: every flight iteration as fast as the BBC Master build it is checked against (upstream ac16ec3: 120,599 cycles/iter =
60,300 NOPs/iter, BBC 16.58 it/s), with game state AND both framebuffers bit-identical to the BBC at every one of the gate's
10,000 iterations. Speed is measured with POISON=0 (poisoning defeats caches; the BBC is never poisoned); correctness with the
default live+POISON gate. Both must pass. The reference root (listing, ref/gate, masks, BBC source) is ELITE_SHARED, default
/Users/ebenupton/elite_cpc_up/ (the old reference 8f903c4 is /Users/ebenupton/elite_cpc/, tag old-ref-8f903c4).

    ./gate.sh     build and run the gate (about 3.5 minutes): prints NOPs/iter and GATE PASS or GATE FAIL.

Gate modes (printed as "gate mode: ..." and in the GATE PASS/FAIL line): live (default when
/Users/ebenupton/elite_cpc/build/live/gate.dead exists) skips, at each snapshot, the bytes the BBC writes before it next
reads them (masks from tools/livemask.mjs; regenerate with tools/livemask.sh; stats: tools/livestats.py MASK).
STRICT=1 ./gate.sh compares every byte not in excl.json, as before. POISON=1 ./gate.sh (live) overwrites every dead byte
with random values after each compare: code that reads a leftover value diverges. Dead temporaries (P Q R S T, X1 Y1,
ZZ, SC, XX15...) need not be left as the BBC leaves them; run POISON=1 when you drop such stores.
Session replays: LIVE=/Users/ebenupton/elite_cpc/build/live/c1.dead [POISON=1] tools/replay.sh ... (cmpagent.py reads LIVE too).

Set ELITE_ROOT=<your tree>/ for any tool run by hand (gate.sh sets it). Trees share /Users/ebenupton/elite_cpc/build/listing.txt,
ref/ and the trace cache there. DON'T write into ref/.

## Compiler
tools/x6z.py compiles the BeebAsm listing of the BBC build to Z80; tools/link.py + link_tail.py lay it out and call
sjasmplus; tools/ovr.py and tools/ovr.d/*.py replace 6502 ranges with hand-written Z80:

    O('B5d', start_addr, end_addr, '''z80 text''')    # replaces items from start_addr up to (not incl.) end_addr
    exec'd with x6z's globals (P.labels, refs, lab, items ...).

Map names: M main, B4, B7c cold, B7 meridian, B5 raster shared, B5d disc window, A polygon window (ANDY), B6 frame layer,
HZ data. Every 6502 instruction at map:addr has the Z80 label L<map>_<ADDR> (hex upper case). The first label of an
override is emitted for you; define any other entry points inside your text (e.g. LB5d_8436:). If a label you reference
is a data address add it first: refs['B5'].add(0x9E00). An SMC operand slot of instruction at a is lab(map,a+1) (O label).
Z80 local labels in overrides must be globally unique: prefix them with your routine.

## Register and flag conventions at any 6502 instruction boundary
A=A, X=C with B=0, Y=E with D=0, HL scratch (never live between instructions). Z80 carry = 6502 carry (normal polarity) at
labels/joins/calls. S,Z = N,Z when live. Native code may use anything inside but B and D MUST be 0 on return.
6502 BIT/CMP-style flags that a caller reads must be honoured: tools/live.py MAP:ADDR shows what is live at an RTS
(conservative: it over-reports; the gate is the real test). IX, IY, BC', DE', HL' are free (interrupts save AF' and BC';
far calls clobber BC' and AF'). Zero page is at Z80 address 0: BBC low RAM below &1F13 is at the SAME address in Z80 memory
(ZP, K%, WP, R_ tables at &0E00...). Everything else moves: use labels.
Interrupts run compiled code (H_VSYNC, SOINT) at any instruction: no global temporaries shared with them.

## Timing: CPC instructions take whole NOPs (1 NOP = 1us)
1: LD r,r ALU r INC/DEC r EX EXX RLA RRA CCF SCF DI EI NOP RLCA RRCA CPL LD SP? (LD SP,HL 2)
2: LD r,n ALU n LD r,(HL) LD (HL),r ALU (HL) LD A,(BC/DE) LD (BC/DE),A INC/DEC rr JR-not-taken ADD HL? (ADD HL,rr 3)
   BIT n,r RES/SET n,r shifts-on-reg(2) JP(HL) 1
3: LD rr,nn JP nn JR-taken POP RET LD (HL),n INC/DEC (HL) ADD HL,rr BIT n,(HL)
4: LD A,(nn) LD (nn),A PUSH ADC/SBC HL,rr shifts on (HL) DJNZ-taken(4, 3 not) OUT(C),r IN r,(C) RET cc taken(4; 2 not)
5: LD HL,(nn) LD (nn),HL CALL LDI LD r,(IX+d) ALU (IX+d)   6: LD rr,(nn) (BC,DE,SP) LD (nn),rr  LDIR per byte
BBC: 2 cycles = 1 NOP-time.  The budget is 79.3K NOPs per flight iteration.

## Screens
Back buffer is at &4000 in CPC layout: address = &4000 + (y&7)*&800 + (y>>3)*64 + col (64 bytes a line, 4 px a byte; the byte
format equals BBC MODE 1 exactly). Table zrl/zrh (page aligned, index y) give the row base low/high. BBC-layout pointers
in compiled code go through CALL zxl (slow, ~40 NOPs; hot paths should be native). Two banks: X bit of ACCCON picks which is at
&4000. Compiled `TSB/TRB &FE34` -> zacc_tsb/trb.

## Debugging
- tools/at.sh ITER: instruction+write differential vs BBC from an iteration (stops at first wrong register/screen write).
- emu/cpce env vars: WLOG=addr (log writes), TAIL=n, TRACE=n, SHOT=iter SHOTF=file.ppm SHOTSTOP=1, PROF=file (then python3 tools/zprof.py file 50).
- tools/show.py MAP:START-END prints 6502 with source. BBC source: solid-elite-bbc-master/1-source-files/main-sources/.
- Data reached through a zero-page pointer in x6z's SCRZP goes through zxl, which sends pages &C0-&FF to a scratch page:
  such data must sit in fixed low RAM, never in a paged segment. link.py fails with "ZXL ..." if it finds a segment-data
  address stored as data or stored to a SCRZP pointer; cpce prints ZXLHI (a gate failure) when zxl gets a &C000+ pointer.
- Compare is against the listing's exact semantics; a mismatch is a bug in your code until proven otherwise.

## Platform notes (grind5)
- Low RAM: the runtime (rt.asm + thunks + variables) starts at &1F1E and may grow up to RTLIM, the lowest fixed data
  in the area above it (fixed data fills [RTMIN=&2480,&2C00] top-down); link.log prints "runtime end .. limit ..".
  The zxl scratch page (KZSCR) is &BF00.
- Screen row 31 (offset &7C0-&7FF of the 2K blocks 0-6 at &4000, i.e. zrl/zrh y 248-255) holds code: zret<k>, zfN<k>
  and the zd<s>_<t>/zc<s>_<k> far-call thunks, one copy per screen bank (constant config bytes, no patching on X
  flips). Never draw there: cpce stops with ROW31WRITE.
- Far calls: @C/@J to a hot target become CALL/JP zd<s>_<t> (direct) or LD HL,t : CALL/JP zc<s>_<k> (pair); the
  rest go through G<s>_<t>. HL is clobbered (as before); A, F, BC, DE kept; BC' and AF' as before.
- ACCCON: CALL zacc_set<m> / zacc_clr<m> (m = the TSB/TRB mask, e.g. 4) from any segment's code (hand-written too)
  needs no A and keeps A, F and C'; link.py makes a per-segment variant. x6z emits it for LDA #m : TSB/TRB &FE34.
- Stack tricks: SPOK.append((label, length)) in an override lets SP sit in [label, label+length] while interrupts
  are disabled (cpce WILD check). Hand-written return drops (POP HL for PLA:PLA) need their caller in the same
  segment: add the pair to kzpart.py's _KZBINDL.
