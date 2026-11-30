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
"$R/gate.sh"
