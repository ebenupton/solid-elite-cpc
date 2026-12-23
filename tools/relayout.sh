#!/bin/sh
# relayout.sh: refresh tools/callw.txt (the segment partitioner's call-edge weights) from a profile of the
# current build, then gate the new layout. Run it after any change that moves hot code between routines (a
# merge, a native rewrite): kzpart places code by these weights, and stale edges cost far calls (~50 NOPs each).
# The edges are written fresh (not max-merged with the old file: stale edges of code that is gone mislead it).
# Usage: ELITE_SHARED=... tools/relayout.sh   (builds and gates the current tree first if build/out is missing)
R=$(cd "$(dirname "$0")/.." && pwd)/
export ELITE_ROOT=$R
[ -f "$R/build/out/elite.lst" ] || "$R/gate.sh" || exit 1
"$R/tools/z80flow/profile.sh" || exit 1
T=$(mktemp)
cd "$R/tools" && python3 zfar.py "$R/build/prof.bin" "$T" && cp "$T" "$R/tools/callw.txt"; rm -f "$T"
# the runs' assembled sizes of this build, for kzpart's next partition (link_tail.py _runsz; docs/parity/layout.md)
[ -s "$R/build/out/runsz.txt" ] && cp "$R/build/out/runsz.txt" "$R/tools/runsz.txt"
# this build's partition, the next search's first start (kzpart.py KZSEED)
[ -s "$R/build/out/kzseed.txt" ] && cp "$R/build/out/kzseed.txt" "$R/tools/kzseed.txt"
# the row-31 thunk choice (link.py ZDP/ZCP) reads tools/farw.txt: the same fresh edges (it was last written at 8a5ec61,
# so busy far sites with newer labels had only the generic thunks)
cp "$R/tools/callw.txt" "$R/tools/farw.txt"
"$R/gate.sh"
