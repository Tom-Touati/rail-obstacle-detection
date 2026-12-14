# usage: run_fold.sh REC PKGS   (store/llr of fold REC already in art/REC)
R=$1; P=$2
bash ~/night_multi/fold.sh $R $R
rm -rf ~/night_multi/repo_$R; mkdir -p ~/night_multi/repo_$R; cp -r ~/night_metrics/repo/eval ~/night_multi/repo_$R/
cp -r ~/night_metrics/repo/solution* ~/night_multi/repo_$R/ 2>/dev/null
cp ~/night_multi/art/$R/store18_v3.npz ~/night_multi/art/$R/llr18_v3.json ~/night_multi/repo_$R/eval/harness/out/step18/
. ~/harness_sw/env.sh
export HARNESS_DATA=~/harness_dino/data SW_CACHE=~/night_multi/nn_$R SW_CACHE_RO=~/night_metrics/nn:~/night_held/nn:~/night_v41j/nn:~/night_v38i/nn:~/night_stable/nn:~/night_sw/nn:~/harness_dino/nn:~/harness_sw/nn:~/night_e/nn:~/night_b/nn:~/night_p2/nn:~/night_swfix/nn X11_OUT=~/night_multi/x11_$R PYTHONPATH=~/harness_dino/pylib TORCH_HOME=~/harness_dino/dinotxt DTXT_VOCAB=~/night_b/bpe_simple_vocab_16e6.txt.gz OMP_NUM_THREADS=1 RS19_STORE=~/night_metrics/rs19 E30_NOPREFIX=1 E30_ONLY=$P
cd ~/night_multi/repo_$R/eval/harness
nice $PY eval30.py v41jh --no-latency --jobs 1 --out ~/night_multi/e30_$R > ~/night_multi/e30_$R.log 2>&1; echo "done $?" >> ~/night_multi/e30_$R.log
