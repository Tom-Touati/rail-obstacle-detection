#!/usr/bin/env bash
# Issue #142 server driver (protocol: eval/out/tests/142_prereg.md). Unpack the package into ~/vc142/pkg, then:
#   nohup bash ~/vc142/pkg/code/eval/vision_compare/seq142/run_142.sh A > ~/vc142/run_A.log 2>&1 < /dev/null &
#   (part A: manifest, baseline Mask2Former, baseline-only scores; then the baseline amendment is committed)
#   nohup bash ~/vc142/pkg/code/eval/vision_compare/seq142/run_142.sh B > ~/vc142/run_B.log 2>&1 < /dev/null &
#   (part B: every candidate stage through the frozen run_models.py, then all reports)
# Reuses the frozen comparison's venv and model cache (~/vision_compare/.venv, ~/vision_compare/hf) read-only, and
# ~/rail_explore/.venv (the venv that made the cached Mask2Former labels) for the baseline and the CPU steps.
set -u
PART=${1:?A or B}
BASE=$HOME/vc142
PKG=$BASE/pkg
CODE=$PKG/code/eval/vision_compare
OUT=$BASE/out
SEG=$BASE/seg
REP=$BASE/reports
CPU_PY=$HOME/rail_explore/.venv/bin/python
VC_PY=$HOME/vision_compare/.venv/bin/python
BUDGET_S=${BUDGET_S:-39600}        # 11 h for both parts together (owner cap 12 GPU h; 1 h kept back)
RESERVE_GB=${RESERVE_GB:-15}
export HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false PYTHONUNBUFFERED=1 SEG
mkdir -p "$OUT" "$SEG" "$REP"
log() { echo "$(date -u +%FT%TZ) [run_142 $PART] $*"; }
free_gb() { df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9; }
used_s() { awk '{s += $3} END {print s + 0}' "$BASE/gpu_stages.txt" 2>/dev/null || echo 0; }
gpu_stage() {   # name cap_s cmd...   (logs start, end and seconds; refuses to start past the budget or the disk floor)
  local name=$1 cap=$2; shift 2
  local left=$((BUDGET_S - $(used_s)))
  if [ "$left" -lt 300 ]; then log "SKIP $name: budget exhausted (${left}s left)"; echo "$name skipped_budget 0" >> "$BASE/gpu_stages.txt"; return 1; fi
  if [ "$(free_gb)" -lt "$RESERVE_GB" ]; then log "STOP $name: disk floor (free $(free_gb) GB)"; echo "$name skipped_disk 0" >> "$BASE/gpu_stages.txt"; return 1; fi
  if [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -gt 0 ]; then log "STOP $name: another GPU job is running"; return 1; fi
  [ "$cap" -gt "$left" ] && cap=$left
  local t0=$(date +%s)
  log "stage $name start (cap ${cap}s, ${left}s of budget left, free $(free_gb) GB)"
  timeout --signal=INT --kill-after=60 "$cap" "$@"
  local rc=$? t1=$(date +%s)
  echo "$name $(date -u -d @$t0 +%FT%TZ) $((t1 - t0)) rc=$rc" >> "$BASE/gpu_stages.txt"
  log "stage $name rc=$rc after $((t1 - t0))s; free $(free_gb) GB"
}

if [ "$PART" = A ]; then
  log "start; free $(free_gb) GB"
  nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv | tee "$OUT/gpu.txt"
  "$CPU_PY" "$CODE/seq142/build_seq.py" select || { log "ABORT select"; exit 1; }
  "$CPU_PY" "$CODE/seq142/build_seq.py" prep || { log "ABORT prep"; exit 1; }
  "$CPU_PY" -m pip freeze > "$OUT/pip_freeze_rail_explore.txt"
  # baseline = tools/rails/segment_rails.py (unchanged) with the Mask2Former snapshot 4772b6b in the default HF cache, offline
  export HF_HUB_OFFLINE=1
  gpu_stage m2f_baseline 5400 "$CPU_PY" "$PKG/code/tools/rails/segment_rails.py" --frames "$PKG/img" --out "$SEG" > "$OUT/log_m2f_baseline.txt" 2>&1
  unset HF_HUB_OFFLINE
  "$CPU_PY" "$CODE/seq142/build_seq.py" gt || { log "ABORT gt"; exit 1; }
  for kn in "3 5" "2 3" "1 1"; do set -- $kn
    "$CPU_PY" "$CODE/seq142/score_seq.py" --pkg "$PKG" --seg "$SEG" --outputs "$OUT" --report "$REP/baseline_k$1n$2" --k $1 --n $2 > "$REP/baseline_k$1n$2.log" 2>&1
    "$CPU_PY" "$CODE/seq142/score_seq.py" --pkg "$PKG" --seg "$SEG" --outputs "$OUT" --report "$REP/baseline_k$1n$2_include_prev" --k $1 --n $2 --include-prev > "$REP/baseline_k$1n$2_ip.log" 2>&1
  done
  log "PART_A_FINISHED; GPU seconds so far $(used_s)"
  exit 0
fi

# ---------------------------------------------------------------- part B: candidates (frozen run_models.py, unchanged)
export HF_HOME=$HOME/vision_compare/hf   # pinned revisions already cached there by the frozen comparison
nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used --format=csv -l 30 >> "$OUT/gpu_util.csv" 2>/dev/null &
SMI=$!
trap 'kill $SMI 2>/dev/null' EXIT
"$VC_PY" -m pip freeze > "$OUT/pip_freeze.txt"
# stage:cap_s, frozen priority order; caps ~2x the expected time for ~4,200 frames / ~800 probes
for s in rtdetr:1800 rtdetr18:1500 depth:2400 owlv2:5400 vlm_smol:3600 vlm_qwen25:1800 oneformer:4500 gdino:6000 vlm_qwen2:1500; do
  name=${s%%:*}; cap=${s#*:}
  now=$(date +%s)
  gpu_stage "$name" "$cap" "$VC_PY" "$CODE/server/run_models.py" --stage "$name" --pkg "$PKG" --out "$OUT" \
    --deadline $((now + cap - 30)) --cap-s $((cap - 60)) > "$OUT/log_$name.txt" 2>&1 || true
done
log "candidate stages done; GPU seconds $(used_s)"
for kn in "3 5" "2 3" "1 1"; do set -- $kn
  "$CPU_PY" "$CODE/seq142/score_seq.py" --pkg "$PKG" --seg "$SEG" --outputs "$OUT" --report "$REP/k$1n$2" --k $1 --n $2 > "$REP/k$1n$2.log" 2>&1
  "$CPU_PY" "$CODE/seq142/score_seq.py" --pkg "$PKG" --seg "$SEG" --outputs "$OUT" --report "$REP/k$1n$2_include_prev" --k $1 --n $2 --include-prev > "$REP/k$1n$2_ip.log" 2>&1
  "$CPU_PY" "$CODE/seq142/score_seq.py" --pkg "$PKG" --seg "$SEG" --outputs "$OUT" --report "$REP/k$1n$2_excl_pilot_scenes" --k $1 --n $2 --exclude-pilot-scenes > "$REP/k$1n$2_eps.log" 2>&1
done
log "PART_B_FINISHED; GPU seconds $(used_s)"
