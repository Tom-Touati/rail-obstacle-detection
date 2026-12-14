# usage: run_job.sh NAME SRC_REPO RS19 E30ONLY HELD(0/1) SKIPRIDE(0/1)   -> ~/night_swbar/swlog_NAME.jsonl (logging-only patch of all30.py)
N=$1; SRC=$2; RS=$3; ONLY=$4; HELD=$5; SKIP=$6; B=~/night_swbar
rm -rf $B/repo_$N; mkdir -p $B/repo_$N; cp -r $SRC/eval $B/repo_$N/; cp -r $SRC/solution* $B/repo_$N/ 2>/dev/null
~/harness/venv/bin/python $B/patch_swlog.py $B/repo_$N/eval/harness/variants/all30.py
. ~/harness_sw/env.sh
export HARNESS_DATA=~/harness_dino/data SW_CACHE=$B/nn_$N SW_CACHE_RO=~/night_multi/nn_rg12:~/night_multi/nn_rg57a:~/night_held/nn:~/night_metrics/nn:~/night_v41j/nn:~/night_v38i/nn:~/night_stable/nn:~/night_sw/nn:~/harness_dino/nn:~/harness_sw/nn:~/night_e/nn:~/night_b/nn:~/night_p2/nn:~/night_swfix/nn X11_OUT=$B/x11_$N PYTHONPATH=~/harness_dino/pylib TORCH_HOME=~/harness_dino/dinotxt DTXT_VOCAB=~/night_b/bpe_simple_vocab_16e6.txt.gz OMP_NUM_THREADS=1 RS19_STORE=$RS E30_NOPREFIX=1 E30_ONLY=$ONLY A30_SWLOG=$B/swlog_$N.jsonl
cd $B/repo_$N/eval/harness; rm -f $B/swlog_$N.jsonl
if [ "$SKIP" = 1 ]; then K=$($PY -c "import eval30; print(eval30.version_key('v41jh'))" 2>/dev/null | tail -1); mkdir -p $B/x11_$N/e30/rows/$K; cp ~/night_metrics/x11/e30/rows/v41jh-a2a05fc9da92-6cc4e22f-66e5d4-9dc2f4/ride.json $B/x11_$N/e30/rows/$K/ride.json; echo "key $K" > $B/job_$N.log; fi
HF=""; [ "$HELD" = 1 ] && HF="--held"
nice $PY eval30.py v41jh $HF --no-latency --jobs 1 --out $B/e30_$N >> $B/job_$N.log 2>&1; echo "done $?" >> $B/job_$N.log
