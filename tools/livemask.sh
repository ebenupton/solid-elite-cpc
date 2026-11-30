#!/bin/sh
# livemask.sh: regenerate the liveness masks of the BBC reference runs (tools/livemask.mjs) into
# /Users/ebenupton/elite_cpc/build/live/: gate.dead (the gate's 10000 iterations) and c1.dead (agent session ref/c1).
# Both runs go in parallel (about 30 minutes). Usage: tools/livemask.sh [SESSION...]   (default sessions: c1)
T=$(cd "$(dirname "$0")" && pwd)
SH=${ELITE_SHARED:-/Users/ebenupton/elite_cpc_up/}; L=${SH}build/live; mkdir -p $L
node "$T/livemask.mjs" gate $L/gate.dead > $L/gate.log 2>&1 &
for s in ${@:-c1}; do node "$T/livemask.mjs" session ${SH}ref/$s $L/$s.dead > $L/$s.log 2>&1 & done
wait
tail -n 2 $L/*.log
