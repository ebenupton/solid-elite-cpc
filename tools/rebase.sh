#!/bin/sh
# rebase.sh: redo the mechanical rebase of this tree onto NEW_SHARED (default /Users/ebenupton/elite_cpc_up/)
T=$(cd "$(dirname "$0")/.." && pwd)/
export NEW_SHARED=${NEW_SHARED:-/Users/ebenupton/elite_cpc_up/}
cd $T/tools && python3 rebase_map.py && python3 rebase_ovr.py > $T/build/rebase_ovr.log && python3 rebase_text.py $T | grep -v UNRES && python3 rebase_infra.py $T
