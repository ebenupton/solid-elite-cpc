#!/bin/sh
# run1.sh FROZEN_OUT(abs, trailing /) OUTBASE(abs) SESSION: one replay + compare with the session's live masks
# (do not edit while a runner is using it: sh reads a script as it goes)
R=/Users/ebenupton/elite_cpc/.claude/worktrees/agent-ac1a5235b15971c62/
F=$1; B=$2; S=$3
N=$(basename $S); O=$B/$N
rm -rf $O
ELITE_ROOT=$R CPCA="${R}build/fr/cpca $F" sh ${R}tools/replay.sh $S $O > $O.out 2>&1
V=$(LIVE=$S/live.dead python3 ${R}tools/cmpagent.py $O 2>&1 | tail -1 | cut -c1-200)
E=$(grep -E "REPLAY|^end" $O/replay.log | tail -2 | tr '\n' ' ' | cut -c1-160)
echo "$N | $V | $E" >> $B/results.txt
rm -f $O/snaps.bin $O/screens.txt $O/disc.dsk
