#!/bin/sh
# replay.sh SESSION OUT [ITERS]: replay an agent session (tools/campaign.sh: events.txt + bbc.snaps/bbc.screens from its
# BBC replay) on THIS tree's build, without the agent: cpca with REPLAY feeds the recorded keys, DKS5 answers and joystick
# values back at the same reads (the session's data disc, or a blank one), then cmpagent.py compares with the BBC.
# SESSION is read only; results go to OUT. ITERS (default: all) stops early, e.g. just past a known difference.
# Extra env (DISCFIX=0, ADUMP=iter, ...) passes through to cpca. Build cpca first (emu/buildagent.sh) and the game.
S=$1; O=$2
R=${ELITE_ROOT:-$(cd "$(dirname "$0")/.." && pwd)/}
case $R in */) ;; *) R=$R/;; esac
I=${3:-$(grep -c '^M ' "$S/events.txt")}
mkdir -p "$O" || exit 1
if [ -f "$S/disc.dsk" ]; then cp "$S/disc.dsk" "$O/disc.dsk"; else python3 "${R}tools/mkdsk.py" "$O/disc.dsk" || exit 1; fi   # (the session's own data disc: its commanders)
ln -sf "$S/bbc.snaps" "$O/bbc.snaps"; ln -sf "$S/bbc.screens" "$O/bbc.screens"
cd "${R}emu" && ELITE_ROOT=$R REPLAY=$S/events.txt AGENT=$I AOUT=$O MAXS=${MAXS:-40000} DISK=$O/disc.dsk ${CPCA:-./cpca} > "$O/replay.log" 2>&1
grep -E "REPLAY|^end|disc comm" "$O/replay.log" | tail -4 | cut -c1-120
python3 "${R}tools/cmpagent.py" "$O" | tail -3 | cut -c1-300
