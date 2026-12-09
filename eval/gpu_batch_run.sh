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
# audit MA4: the solution copies must match the pinned commits (eval/out/tests/solution_manifests.sha256) before every run
sha256sum -c --quiet eval/out/tests/solution_manifests.sha256 || { echo "SOLUTION MANIFEST MISMATCH" >> logs/tests/$key.run.log; exit 1; }
mains=""; for p in "$@"; do [ -L eval/synth4/$p/frames ] || mains="$mains eval/synth4/$p"; done
echo "seg start $(date -u +%FT%TZ) $mains" >> logs/tests/$key.seg.log
if [ -n "$mains" ]; then $PY eval/run_suite.py seg $mains >> logs/tests/$key.seg.log 2>&1; fi
echo "seg end $(date -u +%FT%TZ)" >> logs/tests/$key.seg.log
jobs=""
for p in "$@"; do for kv in ${sols//,/ }; do jobs="$jobs $p:$kv"; done; done
echo $jobs | tr ' ' '\n' | xargs -P 4 -I{} bash -c '
  j={}; p=${j%%:*}; kv=${j#*:}; sn=${kv%%=*}; sd=${kv#*=}
  out=runs/tests/'$key'/${sn}__${p}.csv
  [ -f $out ] && { echo "EXISTS, not reused: $out"; exit 1; }   # audit MA5: no silent reuse
  PERCEPTION_DEV=1 PERCEPTION_SEG=cache:$PWD/eval/synth4/$p/seg '$PY' inject.py --solution $sd/perception.py \
      --package eval/synth4/$p --out $out > /dev/null 2>> logs/tests/'$key'.run.err && echo "run $sn $p ok" || echo "RUN FAIL $sn $p"
' >> logs/tests/$key.run.log
(cd runs/tests/$key && sha256sum -b *.csv > outputs.sha256)            # audit MA3: hashes of the raw outputs
echo "done $(date -u +%FT%TZ)" >> logs/tests/$key.run.log
