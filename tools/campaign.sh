#!/bin/sh
# campaign.sh NAME ITERS [env...]: agent session on the CPC, replay on BBC, compare
N=$1; I=$2; R=/Users/ebenupton/elite_cpc
mkdir -p $R/ref/$N; cd $R/emu
AGENT=$I AOUT=$R/ref/$N ALOG=0 MAXS=${MAXS:-40000} ${CPCA:-./cpca} > $R/ref/$N/agent.log 2>&1
cd $R; tail -3 ref/$N/agent.log | cut -c1-100
IT=$(grep -c '^M ' ref/$N/events.txt)
node tools/replay_bbc.mjs ref/$N $IT 2>&1 | grep -v "^Load\|^Run" | tail -5 | cut -c1-120
python3 tools/cmpagent.py ref/$N | tail -3 | cut -c1-300
