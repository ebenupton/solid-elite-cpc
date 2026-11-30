#!/bin/sh
# profile.sh: run the gate's 10000 iterations with the profilers on (the build in build/out must exist:
# ./gate.sh or cd tools && python3 link.py).  Writes build/prof.bin (ticks), build/profcnt.bin (opcode fetches)
# and build/prof.log.  Profiling does not change the timing (same NOPs/iter as the gate).
R=$(cd "$(dirname "$0")/../.." && pwd)/
export ELITE_ROOT=$R
cd "$R/emu" && clang -O2 -w -I. -o cpce cpce.c || exit 1
LIVE=${LIVEMASK:-${ELITE_SHARED:-/Users/ebenupton/elite_cpc_up/}build/live/gate.dead} MAXS=${MAXS:-4000} PROF="$R/build/prof.bin" PROFCNT="$R/build/profcnt.bin" ./cpce > "$R/build/prof.log" 2>&1
grep -E "flight|STOP" "$R/build/prof.log" | tail -2
