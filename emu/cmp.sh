#!/bin/sh
# differential run against the BBC instruction trace
Z=$(cut -d' ' -f1 ../build/out/zirq.txt); Y=$(cut -d' ' -f2 ../build/out/zirq.txt)
Y2=$(python3 -c "print(hex(int('$Y',16)-2)[2:])")
CMP=${TRC:-../build/trace0.bin} ZIRQ=$Z ZIRQ9=$Y2 MAXS=${MAXS:-100} ./cpce "$@" 2>&1 | python3 ../tools/tr.py
