#!/bin/sh
# exp.sh NAME [ENV=VAL ...]: a link of the current tools/src in a scratch root (build/exp/NAME), log in build/exp/NAME.log
W=/Users/ebenupton/elite_cpc/.claude/worktrees/agent-a40db517f5687642d
N=$1; shift
E=$W/build/exp/$N
mkdir -p $E/build/out && rm -rf $E/tools $E/src && cp -R $W/tools $E/tools && cp -R $W/src $E/src
cd $E/tools && env KZFRES=${KZFRES:-81} "$@" ELITE_ROOT=$E/ python3 link.py > $E.log 2>&1
grep -E "kzpart: cut after|kzpart: KZ4 banks|NO ROOM|stock bank|B7X:|fixed code:|free after|runtime end|KZSTOP|assembler errors|Traceback|Error" $E.log | tail -12 | cut -c1-260
