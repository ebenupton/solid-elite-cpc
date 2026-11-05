#!/bin/sh
cd ~/elite_cpc/tools; python3 link.py 2>&1 | grep -E " error|NO ROOM" | cut -c1-120 | head -4
cd ../emu; WTOL=1 ./cmp.sh "$@" > ../build/c.txt; grep -E "^CMP|^WRITE|^end|^STOP|DIVERG|^flight|^  diff" ../build/c.txt | tail -${N:-8} | cut -c1-130; grep -E "^  B " ../build/c.txt | tail -5; grep -E "^[0-9a-f]{4} L" ../build/c.txt | tail -8 | cut -c1-90
