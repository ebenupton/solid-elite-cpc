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
Dead code: tools/zreach.py dump lists statically unreachable runs in build/out/elite.asm (check each by eye: computed
entries, patched JRs, padding). Compiled 6502 ranges with no caller go in tools/ovr.d/99_dead.py (empty overrides, run
last); hand-written dead bodies are deleted where they are defined. Then relink: a still-needed label fails the link.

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

## Memory map: a stock CPC 6128 (docs/BANKING.md, after BBC Master Elite's banks)
The default build (link.py STOCKL=1; STOCKL=0 is the old 512K-expansion layout) uses the real configurations only:
bank 0 (&0000) and bank 2 (&8000) always (runtime, fixed data, fixed code); segment 0-2 = banks 4-6 at &4000 (C4-C6:
game logic, the cold pass and meridian, the frame layer; bank 3, the dashboard/direct-mode buffer, is then at &C000);
segment 3 = bank 7 at &C000 (C1/C3: the rasteriser and every routine that reads or writes the back buffer, beside the
screen X picks at &4000).  cpce runs a stock build as a stock 6128 (build/out/stock.txt: STOCK=1): a 512K configuration,
C2/C7, code run from a screen bank or from bank 3, a load above bank 7 stop the run; CFGBYTE checks &7FFF.
- The configuration in force is the byte at &7FFF of the bank at &4000 (&C1/&C3/&C4-&C6); zxs holds bank 7's (&C1/&C3,
  the X in force) with &7F after it (LD BC,(zxs)).  In C4-C6 an X flip (zacc_*, @ACC) is only recorded.
- Banks 4-6 keep row 31 of every 2K block (&x7C0-&x7FF) for the far-call thunk copies, row 31 block 7's data and the
  configuration byte, byte for byte the copies in banks 1 and 3 (link_tail COPYB): their code and data are packed into
  the eight 1,984-byte windows between (link_tail _stkpack; markers zqS/zqE<k>_<n> measure each item for the next pass).
- Pins (kzpart KZ4, tools/scrw.txt from cpce SCRPC): code that reads or writes bank 1 goes in bank 7; code that reaches
  bank 3 only goes in banks 4-6 and forms its screen addresses with +&8000: '@S3' (SET 7,H), ZS3A (&8000), ZS3H (&80)
  in the override text, made by link.py's conv only for segments 0-2 (0 elsewhere and on the 512K layout); zxl adds &80
  to H itself in C4-C6.  A screen writer may sit in fixed RAM only when every caller is in bank 7.
- tools/b7x.txt: bank 7 code the link places in fixed RAM (segment 3's for every other purpose).
- A cross-segment SMC store (LD (O..),A to another bank's code) is LD HL,t : CALL zw<s>_<k>: HL is lost; link.py fails
  with ZWHL when the code after it reads HL (k_setbuf7 did, once the four-bank partition put k_pre in bank 7).

## Screens
Back buffer is at &4000 in CPC layout: address = &4000 + (y&7)*&800 + (y>>3)*64 + col (64 bytes a line, 4 px a byte; the byte
format equals BBC MODE 1 exactly). Table zrl/zrh (page aligned, index y) give the row base low/high. BBC-layout pointers
in compiled code go through CALL zxl (slow, ~40 NOPs; hot paths should be native; it computes the CPC address, no page
tables: zrl/zrh at &3A00/&3B00 are the only xt tables). Two banks: X bit of ACCCON picks which is at
&4000. Compiled `TSB/TRB &FE34` -> zacc_tsb/trb.

## Debugging
- tools/at.sh ITER: instruction+write differential vs BBC from an iteration (stops at first wrong register/screen write).
- emu/cpce env vars: WLOG=addr (log writes), TAIL=n, TRACE=n, SHOT=iter SHOTF=file.ppm SHOTSTOP=1, PROF=file (then python3 tools/zprof.py file 50).
  PROFFLIGHT=1 limits PROF/PROFCNT to flight iterations (their sum is then the gate's NOPs/iter); DSTORE=prefix writes a
  dead-store census (per writer: bytes written, bytes never read before rewritten or dead at the snapshot; NOTES.md
  "Speed headroom").
- The disc: python3 tools/mkdsk.py --game solid-elite-cpc.dsk (src/loader.asm as ELITE.BIN, the starting image from cpce
  INITDUMP=file in B0-B7/S0-S6.BIN, tracks 35-39 kept for commanders as hidden CMDRS.SYS).  BOOT=1 DISK=solid-elite-cpc.dsk
  ./cpce boots it from the ROMs, types RUN"ELITE (BOOTKEYS), checks all 128K against the image at the game's entry (the
  loader's 64-byte tail at &3D40 differs: dead stack), then runs on as usual (the gate passes so).  Screenshots:
  SHOTRAW=1 SHOTMS=ms,ms.. or SHOTEVERY=n SHOTF=dir/s%d.pgm, then tools/shot2png.py (true palette, display crop);
  free play: PLAY=ms:key:hold,... (#e0-#e9 = keypad f0-f9).  SJASMPLUS and CPC_ROMS override the tool and ROM paths.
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
  flips). Never draw there: cpce stops with ROW31WRITE. Row 31 of block 7 (&7FC0-&7FFF) holds read-only data, again
  one copy per bank (link.py SCR31: the text decoders' zqx, zqcnt, zhcnt).
- Bank 1's dashboard rows (rows 24-30, offset &600-&7BF of each 2K block) are never shown, compared, written or read:
  the CRTC's dashboard section always shows bank 3 (zirq1: R12=&33), as the BBC shows its dashboard from shadow RAM
  only. They hold read-only data (link.py SCRH1: the Huffman text streams zhst, zqst, 3415 of 3584 bytes), read with
  bank 1 mapped for one instruction (rt.asm zh1r; zh1t turns a linear offset into an address). cpce stops with
  HOLEWRITE on any write there with bank 1 at &4000.
- Runtime room: the global far thunks F_<t> (6 bytes each; how many depends on the partition) go into a low-RAM hole
  or else into the runtime, which must end by RTLIM.  If the runtime overflows (NO ROOM runtime), link.py links
  itself again keeping that many more bytes free above the runtime before it packs fixed code (KZFRES, up to 3
  times; link.log shows "linking again with KZFRES n" and "KZFRES: kept n bytes").
- Far calls: @C/@J to a hot target become CALL/JP zd<s>_<t> (direct) or LD HL,t : CALL/JP zc<s>_<k> (pair); the
  rest go through G<s>_<t>. HL is clobbered (as before); A, F, BC, DE kept; BC' and AF' as before. Check with tools/farcheck.py (below).
- ACCCON: CALL zacc_set<m> / zacc_clr<m> (m = the TSB/TRB mask, e.g. 4) from any segment's code (hand-written too)
  needs no A and keeps A, F and C'; link.py makes a per-segment variant. x6z emits it for LDA #m : TSB/TRB &FE34.
- Alignment inside code: a code unit (pieces that fall through) whose first instruction is DS (-$)&255,0 or ALIGN 64,0
  is placed by link_tail among its segment's aligned data where the pad is least (_AU), so start such a table on its own
  piece (a label right after an unconditional JP/RET, with 30+ bytes before it) instead of mid-unit, where its pad is
  whatever the layout gives (up to 255).  Unread entries of a page table inside code can hold whole routines (no JR in
  or out): 22_raster3's szpt/szyp/szcol (NOTES "Data size"); put a non-label line (;-) after a RET/JP there, or
  link.py splits the block before the next label.
- Stack tricks: SPOK.append((label, length)) in an override lets SP sit in [label, label+length] while interrupts
  are disabled (cpce WILD check). Hand-written return drops (POP HL for PLA:PLA) need their caller in the same
  segment: add the pair to kzpart.py's _KZBINDL.

## Commander Claude regression (tools/regress.sh)
Agent sessions on the CPC, replayed on the BBC reference, compared with per-session liveness masks; coverage of both.

    nohup tools/regress.sh > build/regress/regress.out 2>&1 &     # for ever; kill $(cat build/regress/regress.pid) to stop
    build/regress/log.tsv       one line a session: config, iterations, PASS/FAIL, coverage gain, first divergence, wall time
    build/regress/coverage.md   CPC (Z80, by origin and 6502 routine) and BBC (6502, by routine) coverage, uncovered by feature
    tools/coverage.py reseed [SESSION ...]   replay kept sessions on the build and add their CPC profiles (see below)
    tools/session.sh DIR ITERS [VAR=v ...]   one session by hand (CMDR=preset, CMDRFROM=dir, MONKEY=seed:permille, CURIOUS=1, FAIR=1, SKEW, AJIT ...)

Sessions live in /Users/ebenupton/elite_cpc_up/sessions/regress/ (failing ones whole). The driver freezes the build it runs
(build/regress/run/<build>-<harness>/), so gate.sh and rebuilding meanwhile are safe; a new build is picked up at the next session.
The CPC coverage union belongs to one build. On a new build the driver starts it from the gate's profile, then reseeds it
(coverage.py reseed): every sessions/cov session and the newest sessions/regress ones (RESEED_ITERS, default 200000
iterations) are replayed on the frozen build (cpca REPLAY + PROFCNT, JOBS=4 at once). A replay counts only if the build reads
exactly the session's events (else a desync: logged, not counted). cov/cpc.sources lists what fed the union, cov/reseed.log
every replay; coverage.md has a "What fed the CPC union" section. REGRESS_DIR=dir points coverage.py (and regress.sh) at
another regression directory, e.g. a scratch copy of build/regress for testing.
Pieces: tools/regress_pick.py (next config, aimed at uncovered features), tools/cmdr.py (commander files: presets for missions,
equipment, galaxies, fugitives...; CPC and BBC data discs), tools/coverage.py, tools/bbcsess.mjs (the BBC event feeder and the
joystick hooks, found from DK15), cpca's player options and MONKEY (emu/cpce.c a_env, a_monkey).
Debugging a divergence: tools/replay.sh SESSION OUT [ITERS] (CPC replay on this build), replay_bbc.mjs probes (PEEK=it:map:addr:len,
PCPEEK=map:addr + PCPEEKIT + PCPEEKMEM, RWATCH=addr:from:to, ADUMP=it or from:to) against cpca's (PCDUMP/PCDCFG/PCDIT/PCDMEM, WLOG,
ADUMP=it or from:to: OUT/cpc.buf.<it>, both buffers in BBC layout; MEMDUMP=it: OUT/cpc.ram.<it>, all 128K),
tools/snapat.py DIR ITER LABEL[:LEN] (both snapshots side by side), cmpagent.py ALL=1. Liveness masks (livemask.mjs) ignore the copies
that getzp (disc commands) and F_FRAME (the renderer's zero page) make, and a byte never accessed again before the BBC run stops is dead (TAILSKIP, cmpagent's skip of the last iterations' state, is no longer needed).

## Cold code rewritten for size (tools/ovr.d/70_cold.py)
Code that runs under 0.01 times per gate iteration (most docked screens: chart, market, status, data on a system,
hangar, new-system setup) is replaced by hand-written Z80 written for bytes, not cycles. Rules used there:
- Keep A, X (C), Y (E), the carry and memory exactly as the 6502 leaves them at every call out, every RTS and every
  fall-through or jump into compiled code. TT27/TT68/plf/pr2 and many B4 leaves read the carry: a 6502 AND/ORA under
  a live carry is PUSH AF : AND n : LD L,A : POP AF : LD A,L, an SBC whose carry is read later is CPL : SCF : ADC A,(HL)
  (6502 polarity), a zero test that must keep the carry is INC r : DEC r or INC (HL) : DEC (HL), PLA is POP HL : LD A,H.
- S/Z are left exact where a later branch or the caller reads them (gnum's A = R with Z and carry, YESNO, TT123);
  the callees here read no flags on entry (tools/live.py on the real target, not on the x4_ stub).
- Calls and jumps that may cross a piece boundary are @C / @J (link.py splits an override after RET or JP followed by
  a label, and kzpart may put the pieces in different segments); only JR/DJNZ (never split) and RET stay plain.
  Conditional calls have no @ form: JR over an @C. Local labels: cz<routine><n>, unique across ovr.d and rt.asm.
- Data labels the text uses (JSTGY, HANGFLAG, QQ23_C...) go in refs[...] so x6z emits them.

## Far-call check (tools/farcheck.py)
A far @C/@J goes through a thunk: on entry HL = the target address and B' C' are changed (the global F_ thunk also
changes A' F' and pushes a word; zd<s>_t keeps HL); on return B' C' are changed, and through F_ also HL and A' F'.
A, F (all flags), BC, DE and IX/IY pass unchanged both ways. Whether a site is far depends on the layout, so code that
keeps or passes a value in HL, AF' or BC' across an @C/@J (or relies on H = 0 left by the caller) works until a merge,
a relayout or a JP->JR moves the partition (dm7 on the density merge: 72_gM's TAS7 @J into gmts71 with HL live).
After linking (gate.sh, or tools/link.py):

    python3 tools/farcheck.py [-v]     the far sites of THIS layout (~90 s)
    python3 tools/farcheck.py --all    also every near @C/@J of the hand-written code, as if a layout made it far
    python3 tools/farcheck.py --why LABEL REG...   where routine LABEL reads REG (e.g. H L, "B'") before writing it

Both must print "0 findings". Reported: ENTRY (the callee reads HL / A'F' / B'C' before writing it), AFTER (the
caller reads, after the return, something the thunk changed, e.g. HL kept across the call or returned through F_),
TAIL (the same for a far tail jump, at the routine's callers), XSEG (a direct load/store/jump/address naming a label in
another segment), PTR (a segment address passed in a register to code that dereferences it with another segment
mapped, below). It is tools/z80flow's liveness and callee summaries with the current link's thunk forms (G, pair
zc/kzt, zd, F, @JX) modelled; code it cannot see into (stack games, unresolved jumps) is taken to follow the convention
above (HL and the shadow set dead), and such callees are walked from their entry instead (-v lists them). --all skips
sites that no split point separates from their target (one piece: never far), and calls into the runtime or the
thunks; it includes near sites between code that is in fixed RAM in this layout (link.py picks the fixed code units
per layout: gmph1's @C gmdcs1 was near into fixed code here and far in another layout). The ;@Cn comment link.py puts
before each near @C marks them for it (binaries unchanged). Fix by setting the value inside the callee, or, when it
must come from the caller, use a plain CALL/JP/JR: kzpart then keeps both in one segment.

PTR: a far site maps the target's segment over the caller's, so an address in &C000-&FFFF handed over in registers
means other bytes to the callee (DOSCLI read its OSCLI command through E C, the address of a parameter block in its
callers' segment; czosc reached it by @C, and the layout that put DOSCLI in another segment broke every commander
load; the gate never loads one). Two taint analyses, per register byte: the caller's, from immediate label addresses
(LD rr,label / LD r,HIGH label / LOW label) through LD r,r', ALU, INC/ADD rr, EX, EXX and PUSH/POP; and each routine's
pointer inputs, the entry registers that reach the high byte of an address it dereferences ((rr), (IX+d), LDIR/CPIR/
OTIR.., RLD, JP (HL)), each with the far site after which that happens (in the routine or in what it calls or jumps to,
transitively: czosc pushed and popped E C around another @C, then @C'd DOSCLI). Every call or jump site that passes
the high byte of a label in a segment to such an input is reported unless the label is with the code that
dereferences it: in its segment in this layout, or under --all named by that code itself (link.py then puts the data
with it, or XSEG reports it). Labels in fixed RAM (below &C000) are never reported; HL at a G/X/F site is the thunk's.
Not seen: an address stored to memory and read back as a pointer elsewhere (the zxl case has its own checks: link.py's
ZXL warnings and cpce's ZXLHI). Fix as above: plain CALL/JP so caller, data and callee share a segment, or move the
data to fixed RAM.
