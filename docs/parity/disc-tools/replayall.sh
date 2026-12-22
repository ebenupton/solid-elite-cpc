#!/bin/sh
# replayall.sh ROOT OUTDIR SESSION_DIR...: replay each session on ROOT's build (ROOT/build/out, ROOT/emu/cpca,
# ROOT/tools) with the session's own live mask; one line a session in OUTDIR/results.txt, then DONE.
# ROOT may be a frozen snapshot: a directory holding copies of build/out and emu/cpca and links to tools and src.
R=$1; O=$2; shift; shift
case $R in */) ;; *) R=$R/;; esac
mkdir -p "$O"
for S in "$@"; do
    n=$(basename "$S")
    r=$(ELITE_ROOT=$R STOCKL=1 LIVE=$S/live.dead "${R}tools/replay.sh" "$S" "$O/$n" 2>&1 | tr '\n' ' ' | cut -c1-400)
    echo "$n: $r" >> "$O/results.txt"
    rm -f "$O/$n"/cpc.buf.* "$O/$n"/snaps.bin 2>/dev/null
done
echo DONE >> "$O/results.txt"
