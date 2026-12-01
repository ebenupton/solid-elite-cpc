#!/bin/sh
# regress.sh: the Commander Claude regression, for ever. Each round:
#   - freezes the build it runs (build/out, src/rt.asm, cpca: build/regress/run/<build id>/), so that rebuilding the
#     tree meanwhile changes nothing under a session; a new build gets the gate's CPC profile first (the CPC coverage
#     union belongs to one build), then the kept sessions replayed on it (tools/coverage.py reseed)
#   - picks the next session's configuration (tools/regress_pick.py: aimed at uncovered features; careers continued)
#   - runs it (tools/session.sh: the agent on the CPC, the BBC replay, liveness masks, the compare)
#   - adds its coverage to the unions (tools/coverage.py) and rewrites build/regress/coverage.md
#   - appends a line to build/regress/log.tsv:
#       time session cand mode config iters result gain_cpc gain_bbc first_divergence wall_s
#   - keeps a failing session whole; prunes a passing one to what replays it (events, config, discs, logs), or
#     removes it if it added no coverage and no career goes on from it
# Survives restarts: a session left unfinished (no result) is removed and the numbering goes on. One instance at a
# time (build/regress/regress.pid).
#   start:  nohup tools/regress.sh > build/regress/regress.out 2>&1 &
#   stop:   kill $(cat build/regress/regress.pid)      (the session in progress is dropped at the next start)
#   read:   build/regress/log.tsv, build/regress/coverage.md, build/regress/regress.out
# Sessions go to $SESSIONS (default /Users/ebenupton/elite_cpc_up/sessions/regress).
R=${ELITE_ROOT:-$(cd "$(dirname "$0")/.." && pwd)/}
case $R in */) ;; *) R=$R/;; esac
export ELITE_ROOT=$R
SH=${ELITE_SHARED:-/Users/ebenupton/elite_cpc_up/}
S=${SESSIONS:-${SH}sessions/regress}
G=${REGRESS_DIR:-${R}build/regress}
export REGRESS_DIR=$G
mkdir -p "$S" "$G/cov" "$G/run" || exit 1
if [ -f "$G/regress.pid" ] && kill -0 "$(cat "$G/regress.pid")" 2>/dev/null; then echo "already running: $(cat "$G/regress.pid")"; exit 1; fi
echo $$ > "$G/regress.pid"
trap 'rm -f "$G/regress.pid"; exit 0' INT TERM
[ -f "$G/log.tsv" ] || printf 'time\tsession\tcand\tmode\tconfig\titers\tresult\tgain_cpc\tgain_bbc\tfirst_divergence\twall_s\n' > "$G/log.tsv"
# unfinished sessions from before a restart
for d in "$S"/s*; do [ -d "$d" ] && [ ! -f "$d/result" ] && { echo "removing unfinished $d"; rm -rf "$d"; }; done
freeze() {
    bid=$(shasum "${R}build/out/elite.sym" | cut -c1-12)
    F=$G/run/$bid-$(cat "${R}emu/cpce.c" "${R}emu/buildagent.sh" "${R}emu/agent.patch" 2>/dev/null | shasum | cut -c1-6)    # (the harness too)
    if [ ! -x "$F/cpca" ]; then
        rm -rf "$F"; mkdir -p "$F/build" "$F/src" || return 1
        cp -R "${R}build/out" "$F/build/" && cp "${R}src/rt.asm" "$F/src/" || { rm -rf "$F"; return 1; }
        (cd "${R}emu" && clang -O2 -w -I. -o "$F/cpce" cpce.c && CPCA_OUT=$F/cpca sh buildagent.sh) || { echo "freeze failed"; rm -rf "$F"; return 1; }
        echo "$(date '+%F %T') froze build $bid"
    fi
    export Z80ROOT=$F/ CPCA=$F/cpca CPCAOUT=$F/build/out/
}
gate_profile() {
    # the gate's coverage on this build, and the BBC's once
    if ! grep -q "	cpc	gate-$bid	" "$G/cov/adds.log" 2>/dev/null; then
        echo "$(date '+%F %T') gate profile for build $bid"
        (cd "${R}emu" && LIVE=${SH}build/live/gate.dead MAXS=4000 PROFCNT=$F/gate.prof "$F/cpce" "$F/build/out/" > "$F/gate.prof.log" 2>&1)
        if grep -q "STOP iter 10000" "$F/gate.prof.log"; then python3 "${R}tools/coverage.py" add-cpc "$F/gate.prof" "gate-$bid" > /dev/null
        else echo "gate profile failed: $(tail -2 "$F/gate.prof.log" | tr '\n' ' ')"; fi
    fi
    if ! grep -q "	bbc	gate	" "$G/cov/adds.log" 2>/dev/null; then
        (cd "$R" && node tools/covgate.mjs "$G/gate.pct" > "$G/gate.pct.log" 2>&1) && python3 "${R}tools/coverage.py" add-bbc "$G/gate.pct" gate > /dev/null
    fi
    # the kept sessions replayed on a new build, so that its CPC union starts where the last one was (coverage.py
    # reseed: every sessions/cov session, then sessions/regress ones newest first within RESEED_ITERS
    # iterations; desyncs are logged in cov/reseed.log and not counted). Once a build (cov/reseed.builds).
    if ! grep -qx "$bid" "$G/cov/reseed.builds" 2>/dev/null; then
        echo "$(date '+%F %T') reseed for build $bid"
        RESEED_ITERS=${RESEED_ITERS:-120000} python3 "${R}tools/coverage.py" reseed > "$G/reseed.out" 2>&1
        tail -1 "$G/reseed.out"
        echo "$bid" >> "$G/cov/reseed.builds"
        python3 "${R}tools/coverage.py" report > "$G/report.out" 2>&1
    fi
}
n=$(ls -d "$S"/s[0-9]*/ 2>/dev/null | sed 's/.*\/s0*\([0-9][0-9]*\)\/$/\1/' | sort -n | tail -1); n=$(( 10#${n:-0} ))
while :; do
    freeze || { sleep 60; continue; }
    gate_profile
    n=$((n + 1)); name=$(printf 's%05d' $n); D=$S/$name
    pick=$(python3 "${R}tools/regress_pick.py")
    iters=${pick%% *}; cfg=${pick#* }
    cand=$(echo "$cfg" | tr ' ' '\n' | sed -n 's/^CAND=//p'); mode=$(echo "$cfg" | tr ' ' '\n' | sed -n 's/^MODE=//p')
    career=$(echo "$cfg" | tr ' ' '\n' | sed -n 's/^CAREER=//p')
    echo "$(date '+%F %T') $name $iters $cfg (build $bid)"
    t0=$(date +%s)
    mkdir -p "$D"
    # shellcheck disable=SC2086
    "${R}tools/session.sh" "$D" $iters $cfg > "$S/$name.out" 2>&1
    mv "$S/$name.out" "$D/session.out" 2>/dev/null
    echo "$bid" > "$D/build"
    t1=$(date +%s)
    res=$(cat "$D/result" 2>/dev/null || echo "FAIL 0 no result")
    verdict=${res%% *}; rest=${res#* }; it=${rest%% *}; div=${rest#* }
    gc=0; gb=0
    [ -f "$D/cpc.prof" ] && gc=$(python3 "${R}tools/coverage.py" add-cpc "$D/cpc.prof" "$name" 2>/dev/null || echo 0)
    [ "$verdict" = PASS ] && [ -f "$D/bbc.pct" ] && gb=$(python3 "${R}tools/coverage.py" add-bbc "$D/bbc.pct" "$name" 2>/dev/null || echo 0)
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$(date '+%F %T')" "$name" "$cand" "$mode" "$cfg" "$it" "$verdict" "$gc" "$gb" "$div" "$((t1 - t0))" >> "$G/log.tsv"
    echo "$(date '+%F %T') $name $verdict $it gain cpc $gc bbc $gb $div ($((t1 - t0)) s)"
    # careers go on from a passing session that saved its commander
    if [ "$verdict" = PASS ] && [ -n "$career" ] && [ -f "$D/discout.dsk" ] && python3 "${R}tools/cmdr.py" extract "$D/discout.dsk" "$D/saved" > /dev/null 2>&1 && [ -n "$(ls "$D/saved" 2>/dev/null)" ]; then
        echo "$D" > "$G/career.$career"
    fi
    if [ "$verdict" = PASS ]; then
        rm -f "$D/snaps.bin" "$D/bbc.snaps" "$D/live.dead" "$D/screens.txt" "$D/bbc.screens" "$D/cpc.prof" "$D/bbc.pct"
        if [ "$gc" = 0 ] && [ "$gb" = 0 ] && ! grep -qx "$D" "$G"/career.* 2>/dev/null; then
            rm -rf "$D"           # nothing new and no career goes on from it: its line in the log is enough
        else
            gzip -f "$D/events.txt" 2>/dev/null
        fi
    fi
    python3 "${R}tools/coverage.py" report > "$G/report.out" 2>&1
    tail -1 "$G/report.out"
done
