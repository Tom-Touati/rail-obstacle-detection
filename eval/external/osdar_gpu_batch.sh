#!/bin/bash
# Held-out OSDaR23 sequences: wait for each zip, extract rgb_center + INSPVA + labels, prep locally, segment on the GPU
# server (same model / script as the ride, fp16), copy the masks back.
#   SSH_KEY=<key file> DL=<zip folder> EXT=<extract folder> bash eval/external/osdar_gpu_batch.sh <server ip> <seq> [...]
IP=$1; shift
KEY=${SSH_KEY:?set SSH_KEY to your server key}
ROOT=$(git rev-parse --show-toplevel) || { echo 'run inside the repository clone' >&2; exit 1; }
DL=${DL:?set DL to the folder with the downloaded zips}
EXT=${EXT:?set EXT to the folder with the extracted OSDaR23 sequences}
for n in "$@"; do
  until [ -f "$DL/$n.zip" ]; do sleep 20; done
  python -I -c "
import zipfile, sys
z = zipfile.ZipFile(sys.argv[1])
for m in z.namelist():
    if m.startswith(('rgb_center/', 'novatel_oem7_inspva/')) or m.endswith('_labels.json') or m in ('readme.md', 'calibration.txt'):
        z.extract(m, sys.argv[2])
z.close()" "$DL/$n.zip" "$EXT/$n" && rm -f "$DL/$n.zip"
  python "$ROOT/eval/external/osdar_prep.py" "$EXT/$n" || { echo "PREP FAILED $n"; continue; }
  OUT=$ROOT/eval/external/osdar23/$n
  ssh -i $KEY ubuntu@$IP "mkdir -p ~/ext/$n" && scp -q -i $KEY -r "$OUT/frames" ubuntu@$IP:ext/$n/ &&
  ssh -i $KEY ubuntu@$IP "cd ~/ext/$n && ~/rail_explore/.venv/bin/python ~/rail_explore/segment_rails.py --frames frames --out seg 2>/dev/null | tail -1" &&
  scp -q -i $KEY -r ubuntu@$IP:ext/$n/seg "$OUT/" && echo "SEGMENTED $n" || echo "GPU FAILED $n"
done
echo "ALL DONE"
