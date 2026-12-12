#!/bin/bash
# Step 8 on the GPU server. Run from this folder on your machine:
#     SERVER=user@host SSH_KEY=/path/to/key bash step8_run.sh [offline|system|all] [VARIANT...]
# Nothing is hard-coded: the address and the key come from the environment. On the server everything stays inside ~/harness
# (code copy ~/harness/repo, scratch ~/harness/s8, python ~/harness/venv, models ~/harness/hf, offline). Progress: ~/harness/STATUS.
#   offline  clean negatives count on the step-7 set, the new calibration set (calib8_set.py, calib8_long.py), the offline evaluation
#            (calib8_eval.py, bank = same and loo), the LLR tables and the score-normalisation table -> copied back into out/
#   system   the given variants (default: all v29_s8*) on the real set, every picture; scored against v29_s7k. HELD is computed by the
#            same run but is to be READ only for a variant that wins on DEV (compare.py prints every split: read its HELD lines only for a DEV winner).
set -e
: "${SERVER:?set SERVER=user@host}"; : "${SSH_KEY:?set SSH_KEY=path of the private key}"
what=${1:-all}; shift || true; here=$(cd "$(dirname "$0")" && pwd); S="ssh -i $SSH_KEY $SERVER"
scp -q -i "$SSH_KEY" "$here"/*.py "$here"/*.json "$SERVER":harness/repo/eval/harness/
scp -q -i "$SSH_KEY" "$here"/variants/*.py "$SERVER":harness/repo/eval/harness/variants/
scp -q -i "$SSH_KEY" "$here"/out/llr_*.json "$here"/out/norm8.json "$SERVER":harness/repo/eval/harness/out/ 2>/dev/null || true
ENV='cd ~/harness/repo/eval/harness; export HF_HOME=~/harness/hf HF_HUB_OFFLINE=1 OSDAR=~/harness/ext/osdar23 RG=~/harness/rg RGTRUTH=~/harness/ext/railgoerl24/truth.json PYTHONHASHSEED=0 HARNESS_SET=real OMP_NUM_THREADS=1; PY=~/harness/venv/bin/python; D=~/harness/s8; mkdir -p $D'
if [ "$what" = offline ] || [ "$what" = all ]; then
  $S "$ENV; echo \"step8 offline started \$(date -u)\" >> ~/harness/STATUS
      [ -f ~/harness/s7/calib_emb.npz ] && cp -n ~/harness/s7/calib_meta.json ~/harness/s7/calib_emb.npz \$D/ && \$PY calib8_clean.py \$D > \$D/clean.txt 2>&1
      \$PY calib8_set.py \$D > \$D/set.log 2>&1 && \$PY calib8_long.py \$D > \$D/long.log 2>&1 && \$PY calib8_eval.py \$D > \$D/eval_same.txt 2>&1 && BANK=loo \$PY calib8_eval.py \$D > \$D/eval_loo.txt 2>&1
      cp \$D/norm8.json out/norm8.json; \$PY calib8_llr.py \$D out/llr_clean8.json plain1 u_med > \$D/llr_clean8.txt 2>&1
      \$PY calib8_picture.py \$D \$D/step8_offline.png > /dev/null 2>&1; echo \"step8 offline done \$(date -u)\" >> ~/harness/STATUS"
  scp -q -i "$SSH_KEY" "$SERVER":harness/repo/eval/harness/out/norm8.json "$SERVER":harness/repo/eval/harness/out/llr_*8*.json "$here"/out/
  mkdir -p "$here"/out/step8; scp -q -i "$SSH_KEY" "$SERVER":"harness/s8/*.txt harness/s8/calib8_eval_*.json harness/s8/calib8_meta.json harness/s8/*.jpg harness/s8/*.png" "$here"/out/step8/ || true
fi
if [ "$what" = system ] || [ "$what" = all ]; then
  V="$*"; [ -z "$V" ] && V=$(cd "$here"/variants && ls v29_s8*.py | sed 's/\.py$//' | tr '\n' ' ')
  $S "$ENV; echo \"step8 system runs $V started \$(date -u)\" >> ~/harness/STATUS
      for v in v29_s7k $V; do \$PY run.py --variant \$v --whole --jobs 4 2>&1 | grep 'sequences in\|Error\|Trace\|rror:'; done
      \$PY score.py v29_s7k $V > \$D/score_system.txt 2>&1; for v in $V; do echo \"== v29_s7k -> \$v\"; \$PY compare.py v29_s7k \$v; done > \$D/report_system.txt 2>&1; echo \"step8 system runs done \$(date -u)\" >> ~/harness/STATUS"
  mkdir -p "$here"/out/step8; scp -q -i "$SSH_KEY" "$SERVER":"harness/s8/score_system.txt harness/s8/report_system.txt" "$here"/out/step8/
  scp -q -i "$SSH_KEY" "$SERVER":"harness/repo/eval/harness/out/v29_s8*_real_scores.json harness/repo/eval/harness/table_real.csv" "$here"/out/ 2>/dev/null || true
fi
