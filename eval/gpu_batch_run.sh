#!/bin/bash
# GPU test batch driver (server, folder ~/gpubatch = this repo at the batch commit + data symlinks; see gpu_log.md).
#   bash eval/gpu_batch_run.sh <key> "<sol=dir,...>" <pkg> [<pkg> ...]
# 1) segments the main packages (one GPU job, sequential; radar-variant packages <pkg>__<v> share their main package's
#    segmentation through symlinks), 2) runs every solution through inject.py on every package (CPU, 4 in parallel,
#    dev cache = that package's segmentation), as eval/run_suite.py does. Outputs: runs/tests/<key>/<sol>__<pkg>.csv,
#    logs/tests/<key>.*.log. Packages are made beforehand with eval/inject_synth4.py (commands in the pre-registration).
set -e
cd ~/gpubatch
PY=~/rail_explore/.venv/bin/python
key=$1; sols=$2; shift 2
mkdir -p logs/tests runs/tests/$key
mains=""; for p in "$@"; do [ -L eval/synth4/$p/frames ] || mains="$mains eval/synth4/$p"; done
echo "seg start $(date -u +%FT%TZ) $mains" >> logs/tests/$key.seg.log
[ -n "$mains" ] && $PY eval/run_suite.py seg $mains >> logs/tests/$key.seg.log 2>&1
echo "seg end $(date -u +%FT%TZ)" >> logs/tests/$key.seg.log
jobs=""
for p in "$@"; do for kv in ${sols//,/ }; do jobs="$jobs $p:$kv"; done; done
echo $jobs | tr ' ' '\n' | xargs -P 4 -I{} bash -c '
  j={}; p=${j%%:*}; kv=${j#*:}; sn=${kv%%=*}; sd=${kv#*=}
  out=runs/tests/'$key'/${sn}__${p}.csv
  [ -f $out ] && exit 0
  PERCEPTION_DEV=1 PERCEPTION_SEG=cache:$PWD/eval/synth4/$p/seg '$PY' inject.py --solution $sd/perception.py \
      --package eval/synth4/$p --out $out > /dev/null 2>> logs/tests/'$key'.run.err && echo "run $sn $p ok" || echo "RUN FAIL $sn $p"
' >> logs/tests/$key.run.log
echo "done $(date -u +%FT%TZ)" >> logs/tests/$key.run.log
