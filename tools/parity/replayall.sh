#!/bin/sh
# replayall.sh FROZENROOT OUTDIR [J]: all cov sessions with events.txt + live.dead and regress s00592 s00629 s00633,
# J at a time (default 3), each with its own live masks; one line per session in OUTDIR/summary.txt
F=$1; O=$2; J=${3:-3}
S=/Users/ebenupton/elite_cpc_up/sessions
H=$(cd "$(dirname "$0")" && pwd)
mkdir -p $O; : > $O/summary.txt
( for d in $S/cov/*; do [ -f $d/events.txt ] && [ -f $d/live.dead ] && echo $d; done
  for n in s00592 s00629 s00633; do echo $S/regress/$n; done ) | xargs -P $J -n 1 $H/replay1.sh $F $O
sort $O/summary.txt > $O/summary.sorted
echo "IDENTICAL: $(grep -c IDENTICAL $O/summary.sorted) of $(wc -l < $O/summary.sorted)"; grep -v IDENTICAL $O/summary.sorted
