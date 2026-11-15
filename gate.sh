#!/bin/sh
# gate.sh: build this tree and run the 10000-iteration gate against the BBC reference.
# ELITE_ROOT defaults to the directory holding this script. Prints PASS/FAIL and NOPs/iter.
R=$(cd "$(dirname "$0")" && pwd)/
export ELITE_ROOT=$R
cd "$R/tools" && { python3 link.py > "$R/build/link.log" 2>&1 || { tail -5 "$R/build/link.log"; echo "LINK FAILED"; echo "GATE FAIL"; exit 1; }; }
grep -E " error|NO ROOM" "$R/build/link.log" | head -5
cd "$R/emu" && clang -O2 -w -I. -o cpce cpce.c
MAXS=${MAXS:-4000} ./cpce > "$R/build/gate.log" 2>&1
grep -E "SCREEN|DIVERGED|^end|^flight|WILD|NOPS" "$R/build/gate.log" | tail -5 | cut -c1-100
if grep -q "STOP iter 10000" "$R/build/gate.log" && ! grep -qE "SCREEN|DIVERGED" "$R/build/gate.log"; then echo "GATE PASS"; else echo "GATE FAIL"; fi
if grep -q "error" "$R/build/out/elite.lst"; then grep "error" "$R/build/out/elite.lst" | head -3; echo "ASSEMBLER ERRORS (treat as GATE FAIL)"; fi
