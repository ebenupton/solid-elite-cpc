#!/bin/sh
# gate.sh: build this tree and run the 10000-iteration gate against the BBC reference.
# ELITE_ROOT defaults to the directory holding this script. Prints PASS/FAIL and NOPs/iter.
R=$(cd "$(dirname "$0")" && pwd)/
export ELITE_ROOT=$R
# the stock 6128 layout (docs/BANKING.md: banks 4-6 at &4000, bank 7 at &C000; cpce runs it as a stock 6128, STOCK=1)
# unless STOCKL=0 (the 512K expansion layout)
export STOCKL=${STOCKL:-1}
echo "layout: $([ "$STOCKL" = 0 ] && echo 512K || echo stock 6128)"
cd "$R/tools" && { python3 link.py > "$R/build/link.log" 2>&1 || { tail -5 "$R/build/link.log"; echo "LINK FAILED"; echo "GATE FAIL"; exit 1; }; }
grep -E " error|NO ROOM" "$R/build/link.log" | head -5
cd "$R/emu" && clang -O2 -w -I. -o cpce cpce.c
# Compare mode: live-state (skip the bytes that are dead at each snapshot by the BBC run's liveness masks,
# tools/livemask.mjs) when the masks exist, else strict. STRICT=1 forces strict (every byte not in excl.json);
# LIVEMASK=file picks another mask file; POISON (live only, default on; POISON=0 to disable) overwrites the dead bytes after each compare.
LM=${LIVEMASK:-${ELITE_SHARED:-/Users/ebenupton/elite_cpc_up/}build/live/gate.dead}
if [ "${STRICT:-0}" != 0 ] || [ ! -f "$LM" ]; then MODE=strict; LM=; POISON=; else MODE=live; POISON=${POISON:-1}; [ "$POISON" != 0 ] && MODE="live+POISON" || POISON=; fi
echo "gate mode: $MODE${LM:+ ($LM)}"
LIVE=$LM POISON=$POISON MAXS=${MAXS:-4000} ./cpce > "$R/build/gate.log" 2>&1
grep -E "SCREEN|DIVERGED|^end|^flight|WILD|NOPS|^live:|^ZXLHI" "$R/build/gate.log" | tail -6 | cut -c1-100
# ZXLHI (cpce): zxl got a pointer into &C000-&FFFF, which it sends to the KZSCR scratch page: never in a good run
# (data in a paged segment reached through a SCRZP pointer reads scratch; tools/link.py checks for it statically too)
if grep -q "STOP iter 10000" "$R/build/gate.log" && ! grep -qE "SCREEN|DIVERGED|^ZXLHI" "$R/build/gate.log"; then echo "GATE PASS ($MODE)"; else echo "GATE FAIL ($MODE)"; fi
if grep -q "error" "$R/build/out/elite.lst"; then grep "error" "$R/build/out/elite.lst" | head -3; echo "ASSEMBLER ERRORS (treat as GATE FAIL)"; fi
