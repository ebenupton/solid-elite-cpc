#!/bin/sh
# at.sh ITER [NINSTR]: trace the BBC from iteration ITER (cached), run the differential compare from there
I=$1; N=${2:-1500000}
R=$(cd "$(dirname "$0")/.." && pwd)/
export ELITE_ROOT=$R
S=${ELITE_SHARED:-/Users/ebenupton/elite_cpc_up/}
export ELITE_SHARED=$S
[ -f $S/build/trace_$I.bin ] || node $R/tools/reftrace2.mjs $S/build/trace_$I.bin $N $I > $R/build/rt_$I.log 2>&1
cd "$R/emu"; TRC=$S/build/trace_$I.bin CMPFROM=$I WTOL=1 MAXS=${MAXS:-3500} ./cmp.sh > $R/build/c.txt
grep -E "^CMP|^end|^STOP|DIVERG" $R/build/c.txt | tail -6 | cut -c1-130
grep -E "^WRITE" $R/build/c.txt | grep -v "\[003[6-7ab]\|\[000[a-f]\|\[0013\|\[001[def]" | head -8 | cut -c1-90
grep -E "^  B " $R/build/c.txt | tail -5; grep -E "^[0-9a-f]{4} L" $R/build/c.txt | tail -8 | cut -c1-90
