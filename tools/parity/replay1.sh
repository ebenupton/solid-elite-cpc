#!/bin/sh
# replay1.sh FROZENROOT OUTDIR SESSION
F=$1; O=$2; s=$3; n=$(basename $s); o=$O/$n
ELITE_ROOT=$F/ LIVE=$s/live.dead $F/tools/replay.sh $s $o > $o.out 2>&1
ev=$(grep -c "^M " $s/events.txt)
echo "$n events $ev : $(tail -1 $o.out | cut -c1-80)" >> $O/summary.txt
rm -f $o/snaps.bin $o/screens.txt $o/disc.dsk
