#!/bin/sh
# at.sh ITER [NINSTR]: trace BBC from iteration ITER and run the differential compare from there
I=$1; N=${2:-1500000}
cd ~/elite_cpc
node tools/reftrace2.mjs build/trace_$I.bin $N $I > build/rt_$I.log 2>&1
cd emu; TRC=../build/trace_$I.bin CMPFROM=$I WTOL=1 ./cmp.sh > ../build/c.txt
grep -E "^CMP|^end|^STOP|DIVERG" ../build/c.txt | tail -6 | cut -c1-130
grep -E "^WRITE" ../build/c.txt | grep -v "\[003[6-7ab]\|\[000[a-f]\|\[0013" | head -8 | cut -c1-90
grep -E "^  B " ../build/c.txt | tail -5; grep -E "^[0-9a-f]{4} L" ../build/c.txt | tail -8 | cut -c1-90
