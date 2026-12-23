#!/bin/sh
# kzlayout.sh: re-derive the bank layout (tools/kzseed.txt) for the current code and weights (docs/parity/layout.md
# section 2).  Run after tools/callw.txt / farw.txt are fresh (tools/relayout.sh's profile step) and after any merge
# that changes code sizes.  Steps, all in a scratch root (build/kzl; tools/ and src/ copied, build/out untouched):
#  1. kzpart dumps the partition problem (KZJSON, KZSTOP=json): units, sizes, pins, call weights, data, far sites
#  2. tools/parity/kzsa.py anneals it (sac.c: kzpart's own accounting in C, ~1 s a million steps) from the current
#     seed, under each reserve pair in RES (KZRES46:KZRES7; tighter reserves = more room = fewer crossings, but the
#     estimates may then not link), keeping the KEEP best distinct layouts of each
#  3. a link under those reserves with KZCANDS = all of them: kzpart takes the lowest-cut one that is legal by its own packing (and anneals
#     from it); the link must then fit (no NO ROOM, bank 7's ASSERT, the "stock bank N free" lines)
#  4. the linked partition (build/kzl/build/out/kzseed.txt) becomes tools/kzseed.txt
# Then gate as usual (POISON=0 ./gate.sh; ./gate.sh; farcheck) and profile (tools/parity/xings.py) to see the crossings.
#  (2-3 are repeated for each reserve pair, tightest first, until one links; the pair goes to tools/kzres.txt, which
#  kzpart reads as its defaults, so that a plain link (gate.sh) takes the same layout)
# Env: RES (default "0:-1600 50:-1400 100:-1100 150:-900"), SEEDS (6), IT (3000000), KEEP (4), J (2 annealing runs at once).
R=$(cd "$(dirname "$0")/.." && pwd)/
S=${R}build/kzl
# one run at a time (the scratch root is shared)
mkdir ${R}build/kzl.lock 2>/dev/null || { echo "kzlayout: already running (${R}build/kzl.lock)"; exit 1; }
trap 'rmdir ${R}build/kzl.lock' EXIT
mkdir -p $S/build/out && rm -rf $S/tools $S/src && cp -R ${R}tools $S/tools && cp -R ${R}src $S/src
J_=$S/kz.json
( cd $S/tools && KZJSON=$J_ KZSTOP=json ELITE_ROOT=$S/ python3 link.py > $S/dump.log 2>&1 )
[ -s $J_ ] || { tail -5 $S/dump.log; echo "kzlayout: no dump"; exit 1; }
# 2-3, tightest reserves first: anneal under them, link with them and their candidates; the first that links wins
for rp in ${RES:-0:-1600 50:-1400 100:-1100 150:-900}; do
  r46=${rp%%:*}; r7=${rp##*:}; C=""
  KZRES46=$r46 KZRES7=$r7 KEEP=${KEEP:-4} SEEDS=${SEEDS:-6} IT=${IT:-3000000} J=${J:-2} \
    python3 ${R}tools/parity/kzsa.py $J_ $S/c_${r46}_$r7 ${R}tools/kzseed.txt | grep "^kzsa"
  for f in $S/c_${r46}_$r7.[0-9]*; do C="$C${C:+,}$f"; done
  ( cd $S/tools && KZRES46=$r46 KZRES7=$r7 KZCANDS=$C ELITE_ROOT=$S/ python3 link.py > $S/link_${r46}_$r7.log 2>&1 )
  grep -E "kzpart: (as given|annealing|cut after)|NO ROOM|stock bank|runtime end" $S/link_${r46}_$r7.log | tail -8 | cut -c1-200
  if grep -q "NO ROOM" $S/link_${r46}_$r7.log || grep -q "error" $S/build/out/elite.lst; then echo "kzlayout: reserves $r46 $r7 do not link"; continue; fi
  cp $S/build/out/kzseed.txt ${R}tools/kzseed.txt && echo "$r46 $r7" > ${R}tools/kzres.txt
  echo "kzlayout: reserves $r46 $r7: tools/kzseed.txt and tools/kzres.txt written"; exit 0
done
echo "kzlayout: no reserve pair linked; tools/kzseed.txt unchanged"; exit 1
