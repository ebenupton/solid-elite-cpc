#!/bin/sh
# boot.sh FROZENROOT OUT: the disc boot check (NOTES.md, bankimpl step 7): the playable disc from the frozen build
# (mkdsk.py --game, TMPDIR in build/scr), then cpce BOOT=1 from the ROMs with the gate's live masks and POISON: the
# entry must be reached (BOOT: lines; the 55-byte loader tail differs, as before) and the gate pass from that boot.
F=$1; O=$2; mkdir -p $O/tmp
H=$(cd "$(dirname "$0")/../.." && pwd)
# (this tree's mkdsk.py: the frozen root has no src/loader.asm; its image comes from the frozen build via ELITE_ROOT)
TMPDIR=$O/tmp ELITE_ROOT=$F/ python3 $H/tools/mkdsk.py --game $O/elite.dsk || exit 1
LM=/Users/ebenupton/elite_cpc_up/build/live/gate.dead
cd $F/emu && ELITE_ROOT=$F/ BOOT=1 DISK=$O/elite.dsk LIVE=$LM POISON=1 MAXS=4000 ./cpce > $O/boot.log 2>&1
grep -E "^BOOT|SCREEN|DIVERGED|^end|NOPS|STOP iter" $O/boot.log | head -12 | cut -c1-120
if grep -q "STOP iter 10000" $O/boot.log && ! grep -qE "SCREEN|DIVERGED|^ZXLHI" $O/boot.log; then echo "BOOT GATE PASS"; else echo "BOOT GATE FAIL"; fi
