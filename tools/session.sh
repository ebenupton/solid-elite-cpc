#!/bin/sh
# session.sh DIR ITERS [VAR=value ...]: one regression session (tools/regress.sh runs these), as tools/campaign.sh plus
# coverage, liveness masks and a verdict:
#   1. the data disc: CMDR=preset (tools/cmdr.py: a made-up commander saved as CLAUDE, loaded when first docked:
#      LOAD=CLAUDE unless LOAD is given), CMDRFROM=dir (the commanders a previous session saved: its discout.dsk;
#      a career continued), else blank (tools/mkdsk.py). The BBC gets the same commanders on its game disc (bbcdisc.ssd)
#   2. cpca plays ITERS iterations with the VARs (player options: CURIOUS FAIR SKEW AJIT NOMISSION ...; see cpce.c a_env)
#      recording events.txt, snapshots, screen hashes, PROFCNT (cpc.prof) and the disc it leaves (discout.dsk)
#   3. replay_bbc.mjs replays the events on the BBC reference, with PCTRACE (bbc.pct)
#   4. livemask.mjs session: the BBC replay's liveness masks (live.dead)
#   5. cmpagent.py with LIVE: state and both framebuffers
# Writes DIR/result: "PASS|FAIL <iters> <first divergence or reason>"; logs in DIR. ELITE_ROOT picks the tree (needs
# emu/cpca: emu/buildagent.sh). CPCA=binary and CPCAOUT=build/out directory run another (tools/regress.sh: frozen).
D=$1; I=$2; shift 2
R=${ELITE_ROOT:-$(cd "$(dirname "$0")/.." && pwd)/}
case $R in */) ;; *) R=$R/;; esac
mkdir -p "$D" || exit 1
rm -f "$D/result"
for kv in "$@"; do export "$kv"; done
printf '%s\n' "$@" > "$D/config"
t0=$(date +%s)
fail() { echo "FAIL ${2:-0} $1" > "$D/result"; cat "$D/result"; exit 0; }
# 1. discs
if [ -n "$CMDR" ]; then
    python3 "${R}tools/cmdr.py" make "$D/cmdr.bin" $CMDR || fail "cmdr make $CMDR"
    python3 "${R}tools/cmdr.py" disc "$D" CLAUDE="$D/cmdr.bin" || fail "cmdr disc"
    export LOAD=${LOAD:-CLAUDE}
elif [ -n "$CMDRFROM" ]; then
    mkdir -p "$D/from"
    python3 "${R}tools/cmdr.py" extract "$CMDRFROM/discout.dsk" "$D/from" > "$D/from/names" || fail "cmdr extract"
    [ -s "$D/from/names" ] || fail "no commander saved in $CMDRFROM"
    args=""; for n in $(cat "$D/from/names"); do args="$args $n=$D/from/$n.bin"; done
    python3 "${R}tools/cmdr.py" disc "$D" $args || fail "cmdr disc"
    export LOAD=${LOAD:-$(head -1 "$D/from/names")}
else
    python3 "${R}tools/mkdsk.py" "$D/disc.dsk" || fail "mkdsk"
fi
# 2. the CPC with the agent
( cd "${R}emu" && ELITE_ROOT=$R AGENT=$I AOUT=$D ALOG=0 MAXS=${MAXS:-200000} DISK=$D/disc.dsk DISCOUT=$D/discout.dsk \
    PROFCNT=$D/cpc.prof ${CPCA:-./cpca} $CPCAOUT > "$D/agent.log" 2>&1 )
t1=$(date +%s)
IT=$(grep -c '^M ' "$D/events.txt")
bad=$(grep -E "^(WILD|NOPS|ROW31WRITE|HOLEWRITE|CODEWRITE|ZXLHI|STOP)" "$D/agent.log" | head -1)
[ -n "$bad" ] && fail "CPC: $bad" $IT
[ "$IT" -gt 0 ] || fail "CPC: no iterations" 0
# 3. the BBC replay
( cd "$R" && PCTRACE=$D/bbc.pct node tools/replay_bbc.mjs "$D" $IT > "$D/bbc.log" 2>&1 )
t2=$(date +%s)
#    (an event mismatch stops it: "EVENT MISMATCH want K got M ... at event E (iter I)", the first divergence)
grep -q "^replayed $IT bad events 0 " "$D/bbc.log" || fail "BBC replay: $( (grep -m1 'MISMATCH' "$D/bbc.log" || grep -m1 -E '^replayed|Error' "$D/bbc.log" || tail -1 "$D/bbc.log") | cut -c1-200)" $IT
# 4. liveness masks of the BBC replay, 5. the compare
( cd "$R" && node tools/livemask.mjs session "$D" "$D/live.dead" > "$D/live.log" 2>&1 )
t3=$(date +%s)
grep -q "LIVEMASK OK" "$D/live.log" || fail "livemask: $(tail -2 "$D/live.log" | tr '\n' ' ')" $IT
LIVE=$D/live.dead TAILSKIP=${TAILSKIP:-300} python3 "${R}tools/cmpagent.py" "$D" > "$D/cmp.txt" 2>&1
t4=$(date +%s)
echo "times cpc $((t1-t0)) bbc $((t2-t1)) live $((t3-t2)) cmp $((t4-t3))" > "$D/times"
if grep -q "^IDENTICAL" "$D/cmp.txt"; then echo "PASS $IT -" > "$D/result"
else fail "$(grep -E 'differs' "$D/cmp.txt" | head -1 | cut -c1-200)" $IT; fi
cat "$D/result"
