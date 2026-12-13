# Pretrained rail detectors (exp/rail-models, 13 Dec 2026)

Goal: the actual rail lines (each rail, not the track bed) on our frames, so that switch START (blade tips) and END (second track clear) can be found to about 10 m. Also tried: whether a rail model can replace the Mapillary segmenter in the pipeline (v41e / v41h). evaluate.py was not read or run.

## Models (downloaded from the authors' own release links; none bundled here)
| model | source | weights | licence | output | cost (T4, fp16, unoptimised) | on our frames |
|---|---|---|---|---|---|---|
| Mask2Former-Swin fine-tuned on RailSem19 | HF `BhavanaMalla/Mask2Former_Finetuning_cityscapes_swin_railSem19_50epchs_1ptch_1024` | 190 MB safetensors | **card states no licence**; trained on RailSem19 (CC BY-NC-SA 4.0, non-commercial) | 13 classes; class 3 `rail_raised_rail_embedded` = rail heads, 7 track, 6 human, 9 on-rails, 8 car/truck, 11 trackbed | 164 ms per 1280x720 | **best**: every rail as its own continuous line, including diverging and closure rails |
| BiSeNetV2 (xmba15/rail_marking) | github.com/xmba15/rail_marking (Google Drive link in its README) | 34 MB | code MIT; weights trained on RailSem19 (CC BY-NC-SA 4.0) | rail-raised / rail-track / background at 1024x512 | 33 ms | rails as lines, wider than Mask2Former's; rails beyond about 100 m merge |
| TEP-Net (irtrailenium/train-ego-path-detection) | `tasv.railenium.eu/egopath.zip` (official) | 633 MB zip (6 models); used `chromatic-laughter-5` (regression, EfficientNet-B3) | code MIT; weights and annotations **CC BY-NC-SA 4.0** | our two rails only (left/right polylines) | 18 ms | clean, continuous ego rails; used as OUR main rails |
| Rail-Net (Sampson-Lee/Rail-Detection, Rail-DB) | Google Drive link in its README | 400 MB | MIT | 4 rails x 52 anchor rows | 17 ms | useless here (scattered points) |
Not available: the RAIL-BENCH SegFormer / Mask2Former RailSem19 checkpoints (not released as far as found). Rail-DB and RailSem19 datasets need a form or registration (not downloaded). The Rail-Net repo has unresolved merge markers; `run_models.py` keeps the HEAD side.

## Files
* `run_models.py OUT PKG_JSON...`: runs the four models on package frames. Rail maps go to `OUT/m2f|bise/<pkg>/<stem>.png`, lines to `OUT/lines_<pkg>.jsonl`.
* `draw_switch_frames.py`: the grid `runs/night2/p2_rail_models.jpg` (each labelled switch about 60 m before its blade tips).
* `switch_bev.py MODEL_OUT m2f OUT PKG...`: switch spans. It builds a bird's-eye strip (rails39.Mosaic) of the RailSem19 rail map, centred on TEP-Net's ego rails, so curves and slant cancel. A diverging line is found by a Hough search on meet point x slope (1:30 to 1:5) of a straight line leaving our near rail. The closure rail between our rails gives the blade tips at the far rail. END = where the frog line is 2.07 m out, or the outer line 3.5 m out. Looks are grouped along the line: a switch needs 3 pictures, and each end is the median of the 5 nearest. `--dbg` draws strips. `switch_bev_frozen` on the server is the frozen copy used for validation (`P2_KMIN=30`).
* `run_model39.py`: rails39's unchanged switch pass fed with the model rail map (`P2_CENTRE=tep`: TEP-centred strip). `rails39.py` and `score39.py` are unchanged copies from runs/night2/r_rails.
* `rs19_seg.py` + `eval/harness/live/perception_v41e.py`: v41e, the RailSem19 Mask2Former as a drop-in for camera.M2FSegmenter, with classes mapped to Mapillary ids. `RS19_HYBRID=1` gives v41h: the far crop keeps the Mapillary network.
* `compare_live.py`, `replace_picture.py` (`runs/night2/p2_replace.jpg`), `bev_debug.py`.

## Parameters and what they were set on
KMIN 30: the brief says 1:5 to 1:17, but the strips of the yard turnout (x_rg13_A, tuning) show the rails leaving at 1:28 near the tips. Set on ride and x_rg13_A by eye and score. MINLEN 8 m, TOL 0.10 m, TOUCH 0.6 m, OWN 0.15 m, N_LOOKS 3, NEAR 5: reasoned. D_END 2.07 m: taken from rails39.

## Results (13 Dec 2026)
Switches (score39.py on runs/night2/r_rails/r_rail_labels.json; tuning = ride + x_rg13_A; validation x_rg48_A, x_rg54_A run once per method with its frozen copy):
| method | ride A / B / C tips | B end | yard 13 pass 1 / 2 | val 48 / 54 | false spans: plain 05a / parallel 55 / 46 / 57a (2 km) |
|---|---|---|---|---|---|
| rails39 unchanged on the RailSem19 map, TEP centre | -2.7 / +0.4 / -4.4 | +20 | tips -6.6 / +3.3, ends -45 / -78 | missed / tips -17, end -69 | 0 / 0 / 0 / 3 |
| switch_bev (straight Hough lines, KMIN 30) | -2.8 / +9.1 / -5.3 | +3.9 | missed | missed / missed | 0 / 0 / 1 / 6 |
| switch_pairs (all lines, curvature bounded, intersections; START-only placeholder END) | -3.3 / +3.3 / -4.9 | -1.1 (from 115 m) | missed / tips +1.0 | missed / tips -15 | 0 / 0 / 2 / 19 |
Tried after validation, on tuning only and rejected: an intersection at 0.2 / 0.3 m from our rail instead of touching (`P2_MEET`). The ride tips got worse (-9 / +13 / -10 m) and the yard was hit and miss. Default 0 = the frozen form. `pairs_why.py` prints why each line of a picture is or is not used.
Failures (runs/night2/p2_pairs.jpg): on the external yard turnouts the joining rails are traced but not accepted. They approach our rail over 60 m or more, curved near the 150 m radius bound, and in recording 48 TEP-Net's ego centre drifts off our curved rails.
Segmenter swap (eval30 --csv on full live ride runs; externals not run): v38e 452 / 385 m (near / far worker classified), 2 false-alarm events. v41e (RailSem19 everywhere) 343 / 393 m, 12 events, 'person' on the tripod. v41h (Mapillary far crop) 454 / 417 m, 11 events, 'person' on the tripod. v41h2 (+ RailSem19 human not a person piece) 454 / 418 m, 12 events (29 s/min 'nothing'), 272 rows nearer than 28 m on nothing, no wrong person. Quiet T4, whole-frame segmenter alone (100 ride frames): RailSem19 158 ms (low-resolution einsum) / 164 ms (full), Mapillary 263 ms.
