#!/bin/bash
# Segment a folder of JPEGs on the GPU server with the same script/model as the ride (fp16, native 1280x720) and copy the
# label PNGs back to <dir>/seg/labels.   SSH_KEY=<key file> bash eval/paste_realism_gpu.sh <server ip> <local dir> <name>
IP=${1:?}; DIR=${2:?}; NAME=${3:?name}
KEY=${SSH_KEY:?set SSH_KEY to your server key}
ssh -i $KEY ubuntu@$IP "rm -rf ~/prw/render/$NAME && mkdir -p ~/prw/render/$NAME" &&
scp -q -i $KEY -r "$DIR" ubuntu@$IP:prw/render/$NAME/frames &&
ssh -i $KEY ubuntu@$IP "cd ~/prw/render/$NAME && ~/rail_explore/.venv/bin/python ~/rail_explore/segment_rails.py --frames frames --out seg 2>/dev/null | tail -1" &&
mkdir -p "$DIR/seg" && scp -q -i $KEY -r ubuntu@$IP:prw/render/$NAME/seg/labels "$DIR/seg/"
