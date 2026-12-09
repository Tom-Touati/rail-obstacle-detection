# Exact commands of the GPU test batch (pre-registered 2026-12-09; hashed in PREREG_FROZEN_GPU.txt). Not run as one script.
# SERVER = ~/gpubatch on the GPU server (this branch + solution_v18/_v19 from PR #167 + data symlinks), PY = ~/rail_explore/.venv/bin/python
# LOCAL  = this worktree; ROOT = <main folder>/runs/tests/<key> (small copies of the server outputs; outside git)

# --- once (SERVER)
$PY eval/gpu_batch_server.py solvariants
V3="v16=sols/v16,v18=sols/v18,v19=sols/v19"
V9="v16_map=sols/v16,v16_nomap=sols/v16_nomap,v16_fakemap=sols/v16_fakemap,v18_map=sols/v18,v18_nomap=sols/v18_nomap,v18_fakemap=sols/v18_fakemap,v19_map=sols/v19,v19_nomap=sols/v19_nomap,v19_fakemap=sols/v19_fakemap"

# --- B5 (SERVER)
$PY eval/inject_synth4.py make b5_d5 b5_d15 b5_h70
bash eval/gpu_batch_run.sh b5 "$V3" b5_d5 b5_d15 b5_h70 b5_d5__occnoradar b5_d15__occnoradar b5_h70__occnoradar
$PY eval/gpu_batch_server.py hidden eval/synth4/b5_d5 eval/synth4/b5_d15 eval/synth4/b5_h70

# --- B11 (SERVER)
$PY eval/inject_synth4.py make b11_car_dark_500 b11_car_dark_700 b11_car_white_500 b11_car_white_700 b11_van_dark_500 b11_van_dark_700 b11_van_white_500 b11_van_white_700 b11_truck_dark_500 b11_truck_dark_700 b11_truck_white_500 b11_truck_white_700 b11_car_dark_500_off b11_truck_white_700_off b11_t5a b11_t5b
bash eval/gpu_batch_run.sh b11 "$V3" b11_car_dark_500 b11_car_dark_700 b11_car_white_500 b11_car_white_700 b11_van_dark_500 b11_van_dark_700 b11_van_white_500 b11_van_white_700 b11_truck_dark_500 b11_truck_dark_700 b11_truck_white_500 b11_truck_white_700 b11_car_dark_500_off b11_truck_white_700_off b11_t5a b11_t5b
$PY eval/gpu_batch_server.py pixels eval/synth4/b11_t5a eval/synth4/b11_t5b
for p in <each b11 test-4 package>; do for v in v16 v18 v19; do $PY eval/gpu_batch_server.py cands eval/synth4/$p sols/$v runs/tests/b11/cands/${v}__$p.json; done; done

# --- B12 (SERVER)
$PY eval/inject_synth4.py make b12_f b12_br_person b12_br_block
bash eval/gpu_batch_run.sh b12 "$V9" b12_f b12_br_person b12_br_block b12_f__swap b12_br_person__t0 b12_br_block__t0

# --- B6 (SERVER)
$PY eval/inject_synth4.py make b6_a b6_b
bash eval/gpu_batch_run.sh b6 "$V3" b6_a b6_b b6_a__t2 b6_b__t2

# --- B7 (SERVER)
$PY eval/inject_synth4.py make b7_ctrl b7_fol04 b7_fol06 b7_mesh04 b7_mesh06
bash eval/gpu_batch_run.sh b7 "$V3" b7_ctrl b7_fol04 b7_fol06 b7_mesh04 b7_mesh06

# --- B10 (SERVER), v16 only
for o in 1.0 0.8 0.6; do $PY eval/inject_synth4.py b10 ~/suite/eval/synth $o scenA scenB scenF scenG; done
#   G0: md5 of eval/synth4/b10_<sc>_o1/frames/* == md5 of ~/suite/eval/synth/<sc>/frames/*; then the o1 folders are replaced
#   by symlinks to the existing packages (frames + seg) so v16 runs on the existing segmentation
bash eval/gpu_batch_run.sh b10 "v16=sols/v16" b10_scenA_o0.8 b10_scenB_o0.8 b10_scenF_o0.8 b10_scenG_o0.8 b10_scenA_o0.6 b10_scenB_o0.6 b10_scenF_o0.6 b10_scenG_o0.6 b10_scenA_o1 b10_scenB_o1 b10_scenF_o1 b10_scenG_o1
#   G0 run check: sha256 runs/tests/b10/v16__b10_<sc>_o1.csv == ~/suite/runs/suite/v16__<sc>.csv

# --- every test (LOCAL): copy csv/, pkgs/<pkg>/{frames.csv,labels.json,truth.json,radar.json,pixels.json,hidden.json}, cands/ to ROOT, then
python eval/gpu_batch_score.py <key> ROOT
