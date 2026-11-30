#!/bin/sh
# cpca: cpce with elite-agent linked in (AGENT=iters AOUT=dir ./cpca)
A=${AGENT_SRC:-/Users/ebenupton/elite_cpc/elite-agent/cplayer}
SRC="keyq.c agent.c cfly.c combat.c docked.c drv.c elite_ver.c fair.c flight.c galaxy.c pilot.c ships.c show.c wsp_pilot.c wsp_dock.c"
F=""; for s in $SRC; do F="$F $A/$s"; done
clang -O2 -w -DAGENT -fwrapv -I. -I$A -o ${CPCA_OUT:-cpca}.tmp cpce.c $F -lm && mv ${CPCA_OUT:-cpca}.tmp ${CPCA_OUT:-cpca}
