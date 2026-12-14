# usage: fold.sh NAME [RECORDING...]  -> rebuild store18 + llr18 from regions r18c without those recordings
. ~/harness_sw/env.sh
export HARNESS_DATA=~/harness_dino/data SW_CACHE=~/night_multi/nn SW_CACHE_RO=~/harness_dino/nn X11_OUT=~/night_multi/x11 D16=~/night_d/out_v3
N=$1; shift; O=~/night_multi/od_$N; mkdir -p $O/r18c
for f in ~/night_d/out_v3/r18c/*; do b=$(basename $f); skip=0; for r in "$@"; do case $b in *_x_${r}_*) skip=1;; esac; done; [ $skip = 0 ] && ln -sf $f $O/r18c/$b; done
cd ~/night_d/repo8/eval/harness
$PY dino18.py store $O tag=r18c ~/night_multi/art/$N/store18_v3.npz > ~/night_multi/art/$N.store.txt 2>&1
$PY dino18.py llr $O tag=r18c ~/night_multi/art/$N/llr18_v3.json > ~/night_multi/art/$N.llr.txt 2>&1
echo done $N
