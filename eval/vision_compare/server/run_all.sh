#!/usr/bin/env bash
# Vision-model comparison, server side (eval/out/vision_compare_prereg.md). Run from anywhere:
#   nohup bash ~/vision_compare/pkg/server/run_all.sh > ~/vision_compare/run_all.log 2>&1 &
# Own venv (~/vision_compare/.venv) and HF cache (~/vision_compare/hf); never touches ~/rail_explore.
# Stops cleanly at BUDGET_S (wall seconds from start, install included) and skips a model whose download would break
# the disk cap or the reserve. Every stage is resumable: re-running this script skips finished items.
set -u
BUDGET_S=${BUDGET_S:-9000}          # 2.5 h hard wall budget for this script
DISK_CAP_GB=${DISK_CAP_GB:-40}      # ~/vision_compare may grow to this
RESERVE_GB=${RESERVE_GB:-30}        # free disk that must remain for later fix tests
ONLY=${ONLY:-}                      # optional: space-separated stage list to run (e.g. ONLY="rtdetr depth")
BASE=$HOME/vision_compare
PKG=$BASE/pkg
OUT=$BASE/out
VENV=$BASE/.venv
export HF_HOME=$BASE/hf HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false PIP_NO_CACHE_DIR=1 PYTHONUNBUFFERED=1
START=$(date +%s)
DEADLINE=$((START + BUDGET_S))
mkdir -p "$OUT" "$HF_HOME"
log() { echo "$(date +%H:%M:%S) [run_all] $*"; }
free_gb() { df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9; }
used_gb() { du -s -BG "$BASE" 2>/dev/null | cut -f1 | tr -dc 0-9; }

log "start; budget ${BUDGET_S}s; free $(free_gb) GB; cap ${DISK_CAP_GB} GB; reserve ${RESERVE_GB} GB"
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv | tee "$OUT/gpu.txt"
if [ "$(free_gb)" -lt $((RESERVE_GB + 8)) ]; then log "ABORT: less than reserve+8 GB free"; exit 1; fi

# ---------------------------------------------------------------- venv
if [ ! -x "$VENV/bin/python" ]; then
  PY=python3
  $PY -c 'import sys; assert sys.version_info >= (3, 9), sys.version' || { log "ABORT: need python >= 3.9"; exit 1; }
  $PY -m venv "$VENV" || { log "ABORT: venv failed (apt install python3-venv?)"; exit 1; }
fi
if ! "$VENV/bin/python" -c 'import torch, transformers' 2>/dev/null; then
  log "installing pinned packages"
  "$VENV/bin/pip" install -q --upgrade pip
  "$VENV/bin/pip" install -q torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124 || { log "ABORT: torch install"; exit 1; }
  "$VENV/bin/pip" install -q -r "$PKG/server/requirements.txt" || { log "ABORT: requirements install"; exit 1; }
fi
"$VENV/bin/pip" freeze > "$OUT/pip_freeze.txt"
"$VENV/bin/python" -c 'import torch, transformers; assert torch.cuda.is_available(); print("torch", torch.__version__, "transformers", transformers.__version__, torch.cuda.get_device_name(0))' \
  | tee "$OUT/env.txt" || { log "ABORT: CUDA not available in venv"; exit 1; }
log "install done after $(( $(date +%s) - START ))s; venv+cache $(used_gb) GB"

nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used --format=csv -l 15 > "$OUT/gpu_util.csv" 2>/dev/null &
SMI=$!
trap 'kill $SMI 2>/dev/null' EXIT

# ---------------------------------------------------------------- stages: name, cap seconds, download GB (approx.)
# order = priority (pre-registered); later stages are the first to be cut by the budget
STAGES="rtdetr:600:0.2 rtdetr18:420:0.1 depth:480:0.1 owlv2:720:0.7 vlm_smol:600:1.1 vlm_qwen25:1500:7.6 oneformer:1800:0.9 gdino:1200:0.7 vlm_qwen2:900:4.5"
for s in $STAGES; do
  name=${s%%:*}; rest=${s#*:}; cap=${rest%%:*}; gb=${rest#*:}; gbi=${gb%%.*}; gbi=$((gbi + 1))
  if [ -n "$ONLY" ] && [[ " $ONLY " != *" $name "* ]]; then continue; fi
  now=$(date +%s); left=$((DEADLINE - now))
  if [ $left -lt 180 ]; then log "SKIP $name: budget exhausted (${left}s left)"; echo "$name skipped_budget" >> "$OUT/stages.txt"; continue; fi
  if [ $(( $(used_gb) + gbi )) -gt $DISK_CAP_GB ] || [ $(( $(free_gb) - gbi )) -lt $RESERVE_GB ]; then
    log "SKIP $name: disk (used $(used_gb) GB, free $(free_gb) GB, needs ~${gb} GB)"; echo "$name skipped_disk" >> "$OUT/stages.txt"; continue
  fi
  log "stage $name (cap ${cap}s, ${left}s left)"
  timeout --signal=INT --kill-after=60 $((left - 30)) \
    "$VENV/bin/python" "$PKG/server/run_models.py" --stage "$name" --pkg "$PKG" --out "$OUT" --deadline $((DEADLINE - 60)) --cap-s "$cap" \
    > "$OUT/log_$name.txt" 2>&1
  rc=$?
  log "stage $name rc=$rc after $(( $(date +%s) - now ))s; lines $(wc -l < "$OUT/$name.jsonl" 2>/dev/null || echo 0); disk used $(used_gb) GB"
  echo "$name rc=$rc s=$(( $(date +%s) - now ))" >> "$OUT/stages.txt"
done

log "all stages done after $(( $(date +%s) - START ))s; free $(free_gb) GB"
kill $SMI 2>/dev/null
tar czf "$BASE/out.tgz" -C "$BASE" out && log "results: $BASE/out.tgz ($(du -h "$BASE/out.tgz" | cut -f1))"
log "RUN_ALL_FINISHED"
