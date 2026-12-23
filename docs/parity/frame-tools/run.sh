#!/bin/sh
# run.sh TAG [nolink]: link, then the POISON=0 gate with flight PROF/PROFCNT into build/fr/TAG/ and annotate
R=/Users/ebenupton/elite_cpc/.claude/worktrees/agent-ac1a5235b15971c62/
export ELITE_ROOT=$R
export STOCKL=1
T=$R/build/fr/$1; mkdir -p $T
if [ "$2" != nolink ]; then
cd $R/tools && { python3 link.py > $R/build/link.log 2>&1 || { tail -5 $R/build/link.log; echo LINK FAILED; exit 1; }; }
grep -E " error|NO ROOM" $R/build/link.log | head -5
grep "error" $R/build/out/elite.lst | head -3
fi
cd $R/emu && clang -O2 -w -I. -o cpce cpce.c
LIVE=/Users/ebenupton/elite_cpc_up/build/live/gate.dead POISON= MAXS=4000 PROFFLIGHT=1 PROF=$T/prof.bin PROFCNT=$T/profcnt.bin ./cpce > $T/prof.log 2>&1
grep -E "SCREEN|DIVERGED|^end|^flight|WILD|NOPS|^live:|^ZXLHI|STOP" $T/prof.log | tail -6 | cut -c1-100
cp $R/build/out/elite.lst $T/elite.lst
python3 $R/build/fr/ann.py $T - $T/elite.lst
