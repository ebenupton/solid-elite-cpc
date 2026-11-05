#!/bin/sh
# gate.sh: build this tree and run the 10000-iteration gate against the BBC reference.
# ELITE_ROOT defaults to the directory holding this script. Prints PASS/FAIL and NOPs/iter.
R=$(cd "$(dirname "$0")" && pwd)/
export ELITE_ROOT=$R
cd "$R/tools" && python3 link.py > "$R/build/link.log" 2>&1 || { tail -3 "$R/build/link.log"; echo "GATE FAIL (link)"; exit 1; }
grep -E " error|NO ROOM" "$R/build/link.log" | head -5
python3 "$R/tools/dup.py" "$R/build/out" || exit 1
python3 "$R/tools/imgdsk.py" "$R/build/blank.dsk" "$R/build/out/game.dsk" "$R/build/out/seg3.bin:21" "$R/build/out/seg6.bin:25" "$R/build/out/seg7.bin:29" "$R/build/out/seg8.bin:33" || exit 1
export FASTIMG=${FASTIMG-1}
export DISK="$R/build/out/game.dsk"
cd "$R/emu" && clang -O2 -w -I. -o cpce cpce.c
MAXS=${MAXS:-4000} ./cpce > "$R/build/gate.log" 2>&1
grep -E "SCREEN|DIVERGED|^end|^flight|WILD|NOPS" "$R/build/gate.log" | tail -5 | cut -c1-100
if grep -q "STOP iter 10000" "$R/build/gate.log" && ! grep -qE "SCREEN|DIVERGED" "$R/build/gate.log"; then echo "GATE PASS"; else echo "GATE FAIL"; fi
