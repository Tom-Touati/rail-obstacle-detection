#!/bin/bash
# usage: eval/run_variant.sh <solution_dir> <tag> '<PERCEPTION_OVERRIDE json>'   (ride, dev cache; own_eval summary in eval/out/v23/<tag>)
cd "$(dirname "$0")/.."
MAIN=${RAIL_MAIN:-../home_assignment_25x1}   # the folder with inject.py, frames/, ins.csv, radar.json and tools/rails/seg_m2f (read only)
mkdir -p runs/v23
export PERCEPTION_DEV=1 PERCEPTION_SEG=cache:$MAIN/tools/rails/seg_m2f
[ -n "$3" ] && export PERCEPTION_OVERRIDE="$3"
python $MAIN/inject.py --solution $1/perception.py --package $MAIN --out runs/v23/$2.csv > runs/v23/$2.log 2>&1
python eval/own_eval.py runs/v23/$2.csv --tag v23/$2 --solution-dir $1 > runs/v23/$2.eval.log 2>&1
tail -1 runs/v23/$2.log | cut -c1-200
