#!/bin/sh
# live+POISON gate on the build already in build/out (no relink), then farcheck and farcheck --all
R=/Users/ebenupton/elite_cpc/.claude/worktrees/agent-a40db517f5687642d/
cd $R/emu && ELITE_ROOT=$R LIVE=/Users/ebenupton/elite_cpc_up/build/live/gate.dead POISON=1 MAXS=4000 ./cpce > $R/build/pgate.log 2>&1
grep -E "SCREEN|DIVERGED|^end|^flight|WILD|^live:|^ZXLHI|STOP" $R/build/pgate.log | tail -5 | cut -c1-120
cd $R/tools && ELITE_ROOT=$R python3 farcheck.py 2>&1 | tail -2; ELITE_ROOT=$R python3 farcheck.py --all 2>&1 | tail -2
