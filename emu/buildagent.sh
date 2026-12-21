#!/bin/sh
# cpca: cpce with elite-agent linked in (AGENT=iters AOUT=dir ./cpca)
# The harness's own changes to the player (emu/agent.patch: SUNVIEW ...) are applied to a copy of AGENT_SRC (unless
# AGENT_RAW=1). Refresh the patch: diff -ru orig cplayer > emu/agent.patch, from a directory holding a pristine copy
# (orig) and the edited one (cplayer).
A=${AGENT_SRC:-/Users/ebenupton/elite_cpc/elite-agent/cplayer}
E=$(cd "$(dirname "$0")" && pwd)
T=
if [ -s "$E/agent.patch" ] && [ "${AGENT_RAW:-0}" = 0 ]; then
    T=$(mktemp -d "${TMPDIR:-/tmp}/cplayer.XXXXXX") || exit 1
    cp "$A"/*.c "$A"/*.h "$T/" && patch -s -d "$T" -p1 < "$E/agent.patch" || { echo "agent.patch failed"; rm -rf "$T"; exit 1; }
    A=$T
fi
SRC="keyq.c agent.c cfly.c combat.c docked.c drv.c elite_ver.c fair.c flight.c galaxy.c pilot.c ships.c show.c wsp_pilot.c wsp_dock.c"
F=""; for s in $SRC; do F="$F $A/$s"; done
clang -O2 -w -DAGENT -fwrapv -ffp-contract=off -I"$E" -I"$A" -o ${CPCA_OUT:-cpca}.tmp "$E/cpce.c" $F -lm && mv ${CPCA_OUT:-cpca}.tmp ${CPCA_OUT:-cpca}
r=$?
[ -n "$T" ] && rm -rf "$T"
exit $r
