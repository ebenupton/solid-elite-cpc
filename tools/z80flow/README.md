# tools/z80flow -- static analyses of the linked Z80 build

The Z80 counterpart of beebgame/tools/dataflow (which analyses 6502 code linked by ld65): it reads the
build that tools/link.py makes (build/out: elite.asm, elite.lst, elite.sym, the images, regions.txt,
hooks.txt) and works out, for every instruction, where it came from, what is live into and out of it,
what values the registers, flags and memory bytes can hold, what it costs and how often it runs.  On
top of that: mechanical findings, cross-segment correctness checks, and the windows a grind hands to
parallel agents.

## Running

    mkdir -p build && ./gate.sh                 # (or: cd tools && ELITE_ROOT=$PWD/../ python3 link.py)
    tools/z80flow/profile.sh                    # the gate's 10000 iterations with the profilers on (~1 min)
    python3 tools/z80flow/z80flow.py            # everything (~1 min): build/z80flow/, build/windows/
    python3 tools/z80flow/z80flow.py findings   # or one part: annotate | findings | windows
    python3 tools/z80flow/query.py LINE [REG..] # explain one instruction (LINE = elite.asm line or a label):
                                                # its state, entries, and where each REG is next read
    python3 tools/z80flow/selftest.py [TRACE..] # the checks below (TRACE: emu/cpce TRACEIT=i TRACEN=n output)
    python3 tools/z80flow/costcheck.py          # the NOP table against the profile's measured costs

ELITE_ROOT selects the tree (default: the one holding this directory).

| output | what |
|---|---|
| build/z80flow/elite.ann.asm | elite.asm with every instruction line annotated (below) |
| build/z80flow/findings.md, .json | cross-segment correctness hazards first; then savings ranked by NOPs/iteration |
| build/z80flow/summary.md | model notes, unresolved exits, unsummarised callees, SMC sites, hot-code origin check |
| build/windows/NNNN.md, index.md, index.json | one brief per window, ranked; the index |

## Files

* `z80.py` -- decoder (every documented opcode, IX/IY halves, DD CB), CPC costs in whole NOPs (taken /
  not taken), register/flag effects, concrete semantics (for the tests)
* `model.py` -- the build as a program: instructions vs data, address spaces, labels, images, ORIGINS
* `dom.py` -- the abstract byte (copied from beebgame's dom.py: interval + known bits + small value set)
* `zdom.py` -- the Z80's 8-bit and 16-bit operations on it, flags exact where possible (self-test inside)
* `analysis.py` -- CFG, entries, thunks, SMC, the interrupt, stack slots, summaries, liveness
* `forward.py` -- forward values (abstract interpretation)
* `annotate.py`, `findings.py`, `windows.py`, `z80flow.py` (driver), `prof.py` (profiles), `query.py`,
  `selftest.py`, `costcheck.py`, `config.py` (the assumptions the analysis cannot derive), `profile.sh`

## The model

**Instructions vs data.** sjasmplus's listing gives the address of every source line of elite.asm; a line
whose statement (after an optional `label:`) is a Z80 mnemonic is an instruction, decoded from the image
it was assembled into (and checked against the listing's bytes: 0 mismatches); DB/DW/DS lines are data.
**Address spaces:** -1 = fixed RAM (rt/im/xt/fix images, everything below &C000), k = segment k paged at
&C000 (seg<k>.bin), so the same &C000+ address in two segments is two instructions.  A memory byte's key is
its address below &C000, else (segment, address) seen from the accessing code's segment.

**Origins.** link.py emits comment markers (comments only: the binaries are byte-identical and the gate's
NOPs/iter unchanged): after each override's labels `; @ovr <file>:<O() line> <map>:<start>-<end> top
<file>:<line>`, after other labels in compiled code `; @x <map>:<addr>` (so a piece kzpart splits at any
label keeps its origin), and `; @rtx <file>:<line>` before each RTX platform block.  Each instruction's
origin is then one of: an override (tools/ovr.d file, O() call line, the 6502 range it replaces, and the
source line its text came from, matched with f-string `{...}` as wildcards: 99% of override instructions
get a line, 82% of them a line with the same mnemonic, the rest the nearest matched line); compiled
6502 (map:addr, with the 6502 source line from build/listing.txt via tools/model.py); src/rt.asm (line);
or the thunks link_tail.py generates.  Every instruction has one.

**CFG.** JP/JR/DJNZ/CALL/RST/RET/RET cc/RETI/RETN, JP (HL)/(IX)/(IY) (resolved when the forward pass knows
the register), HALT, fall-through into data (an exit).  A &C000+ target named by a label resolves to that
label's segment (fixed code like zirqcall maps it first).  **Far calls**: a CALL/JP to a thunk (F_x,
G<k>_x; also CALL zjphl / CALL zfarS<k> with HL known) is a call to x plus the thunk's own effect, from
rt.asm / link_tail.py: HL, A', F' and B' clobbered (B' = &7F, HL = zcfg after zfarS), zcfg written,
zcfg/zxs read; a JP to a thunk is a tail call.  **Entries**: call targets, address-taken labels (any
reference in the source other than a direct CALL/JP/JR/DJNZ operand; thunk lines excluded), code with no
predecessor, zstart, the interrupt handlers.

**Self-modifying code.** A direct store (`LD (nn),A`, `LD (nn),HL`, ...) into an instruction's bytes, a
store through a pointer the forward pass resolves to one address, a zfw store (HL and (zfws) known), or an
immediate naming the inside of an instruction (`LD HL,O..` / `label+1`) marks the instruction: an operand
patch makes the operand unknown (a load gives ?, a store may write anywhere, a CALL is unknown), an opcode
patch makes it a barrier (everything live, nothing known after).  A patched JP/JR whose every patch stores
a value the forward pass bounds gets the target set those values give (Duff's-device `JR $` patched with
`LD (x+1),A`), else it is an exit.

**Liveness** (backward, interprocedural, to a fixpoint): registers A..L, IXH IXL IYH IYL, the six flags
S Z H P/V N C separately, the shadow set (A', F' as six flags, B'..L'), SP, the stack slots of the current
routine, and every memory byte named directly or through a resolved pointer (the universe; a pointer
access with an unknown address reads/writes all of it).  EX AF,AF' / EXX / EX DE,HL / EX (SP),HL are
permutations.  PUSH/POP: within a routine whose stack heights are consistent, a PUSH writes slot h (two
bytes) and a POP reads it back, so `PUSH AF ... POP AF` does not make A and F live across unless they are
used; elsewhere PUSH reads its pair and POP writes it.  CALL: the callee's summary -- registers/flags/memory
read before written, must- and may-define (registers whose value IDENTITY reaches every RET through
EX/EXX/PUSH/POP/LD r,r count as preserved and pass straight through), memory may-read/may-write/must-write.
RET: what the callers of every routine holding it read after the call, memory included: a store is dead
only if every path overwrites it before reading it, across returns, up to the next main-loop iteration.
The main-loop hook (MLOOP, hooks.txt) reads the gate's compared regions (regions.txt less
ref/gate/excl.json), so they are live there; the DKS5 hook reads A.  A callee with stack games (SP
changed, unbalanced, POP below its entry, zdrop), an unresolved exit or RETI is unknown: it reads and
clobbers everything; a routine that calls zdrop returns with everything live.  Address-taken labels return
with everything live, except "internal" ones (referenced only from their own routine, inside a called
routine's body: patched jump targets), which return for that routine.

**The interrupt** (zirq at &3F3F, a JP patched among kzirqc/kz2n2/kz2n3/kz2n4/zirq1/zirq5, and the game
code zirqcall calls: H_VSYNC and SOINT) may run between any two instructions: every byte it reads is
live everywhere, every byte it writes is never known.  Its handlers are checked (value identity, as for
summaries) to give back every register: they do.  Interrupts are taken to be enabled everywhere.

**Forward values** (forward.py): per instruction, the state before it -- each 8-bit register an abstract
byte (dom.py), `≡byte` equalities between a register and a memory byte, the flags 0/1/unknown, a 16-bit
interval for pairs where bytes lose it (pointer arithmetic), memory bytes the code names (trackable: not
written by the interrupt, not code, stack or screen), the values pushed in the routine.  Entries reached
only by CALL start from the join of their call sites (context-insensitive), others from nothing known; a
call keeps the caller's values for what the callee cannot change and takes the join of the callee's RET
states for what it can.  Branches refine (Z after INC/DEC/AND/OR..., CP n's C and Z, DJNZ's B); an edge a
known flag rules out is not followed.  Widening after 12 visits of a loop head, top after 40.  Harness hooks
(RDK, DKS5, JOY, NOISE, LL5, BAY...) are taken to rewrite all memory (and C at DKS5).

**Costs** (z80.py): the CPC's whole-NOP costs (HACKING.md's table, completed for every opcode).
costcheck.py compares each instruction form with the profile: all 124 forms executed 50+ times lie within
their static cost +-0.5 NOP (the CPC's wait states of one instruction partly land on the next fetch, so
single 7T instructions measure 1.75, 4T ones 1.15), and the static table summed over the whole run is
within 0.6% of the measured total (interrupt acknowledges and the wait-state remainder).

**Execution counts**: emu/cpce.c gained `PROFCNT=file` (opcode fetches per segment and PC, beside PROF's
ticks; off by default, the gate unchanged: 94,822 NOPs/iter with it on).  Count = fetches at the first
byte; per iteration = / 10000 (the gate's main-loop iterations).  A conditional instruction's NOPs/iter
uses its measured ticks (the real taken/not-taken mix); the rest count x static cost.

## Assumptions (config.py and above)

* config.POINTER_HINTS: SOINT's IX walks the three sound-channel records LM_2A85..+2 (a loop with a separate
  counter: the analysis is not relational).  Reported in summary.md when used.
* The stack is &3D00-&3DFF; screen &4000-&7FFF (stores never dead, values never known: two banks alias).
* The CPC decodes I/O ports by their high byte: OUT (C),r / IN r,(C) read B only.
* Address-taken labels inside a routine are entered at the stack height of their position.
* Not modelled: DI regions (interrupts assumed possible everywhere: conservative), NMI, the disc code's
  timing, code reached only by computed jumps the forward pass cannot bound (no forward state: 126
  instructions, listed as unreached; their liveness is still computed).

## Notation (annotations and briefs)

    LD A,(HL)   ;| A=? B=$00 C=0..3 D=$00 E=? H=$4F L=? SZHVNC=??0?01 | HL=&4F12=$07 | in:B C D H L fC out:A B C D fC | x12.3 2n =24.6

The state BEFORE the instruction: registers (`$xx` one value, `lo..hi`, `{a,b}`, `%xx01xxxx` known bits,
`?` anything; `≡name` equal to that memory byte; IX/IY halves and shadow registers only when known), flags
S Z H V(P/V) N C as 0/1/?, a pair's interval (`HL=&4000..&40FF`), `stk:n` pushes outstanding (`stk:?` no
stack model); `never`/`always` for a decided conditional; `SMC-op`/`SMC-opc`; `EXIT?(why)` for an
unresolved exit; the memory operand's address and value; liveness (`stkNl/h` = stack slot N, low/high
byte; `stk*` every slot; `dead` = a store nobody reads); executions per iteration, cost, NOPs/iteration.

## Findings

Cross-segment correctness first: a store/load/jump/address-of naming a label in another segment's
&C000-&FFFF from segment code (or from fixed code, which runs with any segment paged).  Stores that go
through zfw are checked instead (the zfws segment must be the label's).  Then savings (each claimed for
every modelled path; findings overlap; each still needs the gate): dead_store, dead_insn, noop,
redundant_load, known_store, const_load, branch_never / branch_always, jp_jr (JP cc -> JR cc: 1 NOP per
not-taken execution, estimated from the fall-through's count, and 1 byte), tail_call (CALL x / RET ->
JP x, thunks included), ld0_xor, cp0_or; ranked by NOPs per iteration, then bytes.

## Windows (the grind)

Every instruction, in regions of one origin (one override, one map of compiled code, the runtime, RTX,
thunks), cut into windows of 64 instructions at a stride of 32 (the last one ends at the region's end).
Ranked by NOPs per iteration excluding busy waits (loops polling a byte the interrupt writes, e.g.
WSCAN: shown, flagged WAIT, not counted); never-executed windows rank last by size, with a bytes objective
(the build should fit a stock 128K machine).  Each brief: origin (file, O() call, matched source lines and
an excerpt of them; for compiled code the 6502 source lines), size and time, objective, entry points
(with live-in), exits (with live-out, callee effects), SMC in and into the window, the annotated code, the
interrupt's memory, and the rules (conventions from HACKING.md, what must be preserved, the notation, the
proposal format).  A reviewer/skeptic farm as in beebgame's dataflow README applies; proposals are edits
to the ORIGIN file, verified by ./gate.sh.

## Validation (selftest.py)

* zdom: every abstract operation (ADD ADC SUB SBC AND XOR OR CP, INC DEC, the rotates/shifts, BIT SET RES,
  CPL NEG, 16-bit ADD/ADC/SBC HL and INC/DEC rr) against the concrete semantics: 4.6 million checks
  (ZDOM_N=3000), 0 bad.
* model: 0 decode mismatches; every instruction has an origin; the 200 hottest instructions:
  189 override, 7 compiled, 3 runtime, 1 thunk.
* hand-checked summaries of rt.asm routines against their documented contracts (zxl keeps A F BC E and
  reads only HL; zbit keeps A, reads A HL C, defines S Z PV; zacc_tsb keeps AF; zfw keeps AF BC and may
  write anywhere); the interrupt handlers give back every register; a synthetic cross-segment store is
  flagged.
* forward soundness against two emulator traces (1.5 million instructions each, from iterations 3000 and
  7500): every traced register and flag value lies inside the forward state (8.5 million values
  narrower than "anything" checked), and every executed instruction has a forward state.
* liveness spot checks with query.py (e.g. the `LD B,0` dead stores in the raster's szm_* paths: every
  path to szg_rz redefines B first).
