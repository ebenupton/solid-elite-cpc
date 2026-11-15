#!/bin/sh
# campaign.sh NAME ITERS [env...]: agent session on the CPC, replay on BBC, compare
# The tree is ELITE_ROOT, else the one holding this script; results go to $CAMPAIGNS/NAME (default <tree>/ref/NAME).
# The CPC gets a blank data disc of its own (saves and reloads go there); the BBC replay saves on its own disc image.
N=$1; I=$2
R=${ELITE_ROOT:-$(cd "$(dirname "$0")/.." && pwd)/}
case $R in */) ;; *) R=$R/;; esac
D=${CAMPAIGNS:-${R}ref}/$N
mkdir -p "$D" || exit 1
python3 "${R}tools/mkdsk.py" "$D/disc.dsk" || exit 1
cd "${R}emu" && ELITE_ROOT=$R AGENT=$I AOUT=$D ALOG=0 MAXS=${MAXS:-40000} DISK=$D/disc.dsk ${CPCA:-./cpca} > "$D/agent.log" 2>&1
tail -4 "$D/agent.log" | cut -c1-100
IT=$(grep -c '^M ' "$D/events.txt")
cd "$R" && node tools/replay_bbc.mjs "$D" $IT 2>&1 | grep -v "^Load\|^Run" | tail -5 | cut -c1-120
python3 "${R}tools/cmpagent.py" "$D" | tail -3 | cut -c1-300
