#!/bin/sh
# sessat.sh SESSION ITER OUT [NINSTR]: instruction-level differential (as at.sh) of an agent session from iteration ITER:
# the BBC replays SESSION's events (tools/sesstrace.mjs, trace cached in OUT), the CPC replays them on this tree's build
# (cpca REPLAY, emu/buildagent.sh) and compares from ITER. Report in OUT/c.txt.
S=$1; I=$2; O=$3; N=${4:-3000000}
R=${ELITE_ROOT:-$(cd "$(dirname "$0")/.." && pwd)/}
case $R in */) ;; *) R=$R/;; esac
mkdir -p "$O" || exit 1
[ -f "$O/trace_$I.bin" ] || node "${R}tools/sesstrace.mjs" "$S" "$O/trace_$I.bin" $N $I > "$O/trace_$I.log" 2>&1
if [ -f "$S/disc.dsk" ]; then cp "$S/disc.dsk" "$O/disc.dsk"; else python3 "${R}tools/mkdsk.py" "$O/disc.dsk" || exit 1; fi   # (the session's own data disc: its commanders)
Z=$(cut -d' ' -f1 ${R}build/out/zirq.txt); Y=$(cut -d' ' -f2 ${R}build/out/zirq.txt)
Y2=$(python3 -c "print(hex(int('$Y',16)-2)[2:])")
cd "${R}emu" && ELITE_ROOT=$R REPLAY=$S/events.txt AGENT=$((I+3)) AOUT=$O MAXS=${MAXS:-40000} DISK=$O/disc.dsk \
  CMP=$O/trace_$I.bin CMPFROM=$I ZIRQ=$Z ZIRQ9=$Y2 WTOL=1 ${CPCA:-./cpca} 2>&1 | python3 ${R}tools/tr.py > "$O/c.txt"
grep -E "^CMP|^end|^STOP|DIVERG|REPLAY" "$O/c.txt" | tail -6 | cut -c1-130
grep -E "^WRITE" "$O/c.txt" | head -8 | cut -c1-110
