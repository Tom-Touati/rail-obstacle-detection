# Solution v42p: v41j (round 2) with a learned switch word, one picture behind

**v42p changes only the word of an echo at a switch.** v41j says 'object on switch' once a foot-matched camera detection holds on 3 of the last 5 pictures. v42p says it once the mean of a masked-DINOv3 reconstruction score between the rails reaches a fixed threshold. The mean is over the latest three scored pictures (j, j-2, j-4). Otherwise the word is 'empty switch'. As in v41j the word only moves forward, and the confidence is untouched.
* The score of picture i runs in its own thread and CUDA stream and is read from picture i+1 on (`mdsw_lag`).
* The strip's DINOv3 features of picture i are computed during the core front end (`par_strip`). They use the axis of picture i-1, so the inputs are unchanged.
* The scorer is loaded and warmed up in the constructor.
* Code: `harness/variants/mdsw.py`, plus the `mdsw`, `mdsw_lag` and `par_strip` keys and `Layer.prefetch` / `Layer.mdsw_on` in `all30.py`.
* `V42P=0` runs v41j exactly (rows SHA-256 16b07e51...).

Entry point: `perception.py` (class `Perception`, no arguments). It builds the camera / radar / INS front end in `core/`, the track
layer (`harness/variants/all30.py`) on top of it, and the camera-only output gate. This is the cleaned copy of the submitted code: the
variant chain, the development switches and the code that does not reach a row are gone. It writes the same `results.csv`
byte for byte (SHA-256 16b07e5183dfc5d4504945ecf76121cb3b1484f9c279d932d86d697976144137, checked with `eval/clean_check.sh full`).

What v41j changes against v38i:

- **Hybrid segmenter.** The whole frame goes through a Mask2Former fine-tuned on RailSem19 (`rail_models/rs19_seg.py`). Its classes are mapped to the Mapillary ids that the pipeline reads. The 4x far crop keeps the Mapillary Mask2Former, because it supplies the person map. RailSem19 'human' is not used as a person piece directly. It counts only where the far crop confirms it (`hconf`, below).
- **Camera-only output gate** (`rail_models/fix_v41i.py`). A row that has no radar behind it is reported only after its id has lasted 5 pictures (1 s), and only at 28 m or more (the bottom image row).
- **Track-layer changes** in `all30.py`: `EDGE_PX`, `foot_route`, `sw2`, `hconf`, `hole_rails`, `span_edge` (see "Decisions since v38e").

## Files

Per picture: `perception.Perception.on_frame` -> `core/perception.py` (ego motion, radar tracks, segmentation and its `FrameView`, horizon
drift, far crop, rail holes; returns its state) -> `all30.Layer.step` (tracks and rows) -> `fix_v41i.Gate`.

| file | what |
|---|---|
| `perception.py` | entry: builds the three parts, maps the layer's rows to the injector's columns |
| `core/perception.py` | front end: per picture the state the track layer reads (`odo`, radar `objects`, `view`) |
| `core/camera.py` | `FrameView`: the segmenter's labels in track geometry (rail band, horizon, pieces in our corridor) |
| `core/tracking.py` | INS odometer and pitch (`Ego`), radar tracks as still objects (`RadarTracks`) |
| `core/crop25.py` | the 4x far crop and its Mapillary network, cued by radar objects 200-700 m ahead |
| `core/railblob.py` | the expected rail of each picture, missing-rail holes and their tracks |
| `core/params.py` | the front end's numbers (camera calibration, radar bookkeeping, drift tracker) |
| `rail_models/rs19_seg.py` | the whole-frame RailSem19 segmenter |
| `rail_models/fix_v41i.py` | the camera-only output gate |
| `harness/variants/all30.py` | the track layer; every number is a key of `DEF` in its head, with where it was set |
| `harness/variants/span38.py` | the switch spans |
| `harness/variants/dino16.py`, `dino18.py` | the DINOv3 strip detector (straightened track strip, anomaly regions) |
| `harness/variants/dtxt30.py`, `nmap39.py` | the dino.txt namer and its name check |
| `core/*.json`, `rail_models/*.json`, `harness/out/` | prepared files (see the artefacts table) |

## How to run

Run from the assignment package folder (`frames/`, `frames.csv`, `ins.csv`, `radar.json`, `inject.py`):

```
export HF_HOME=<Hugging Face cache holding facebook/mask2former-swin-large-mapillary-vistas-semantic>  HF_HUB_OFFLINE=1
export RS19_M2F=<local folder of the RailSem19 Mask2Former (config.json, model.safetensors, preprocessor_config.json)>
export D16_V3=<local folder of facebook/dinov3-vits16-pretrain-lvd1689m>    # gated model, Meta's DINOv3 licence
export TORCH_HOME=<folder whose hub/ holds facebookresearch_dinov2_main and checkpoints/ with the dino.txt weights>
export PYTHONPATH=<folder with ftfy 6.3.1 and wcwidth 0.9.6>                 # only if they are not installed; dino.txt's text module imports ftfy
export PYTHONHASHSEED=0
python inject.py --solution <path>/solution/perception.py --out results.csv
```

To get the RailSem19 weights at the pinned revision (they are public, no token needed):
`huggingface-cli download BhavanaMalla/Mask2Former_Finetuning_cityscapes_swin_railSem19_50epchs_1ptch_1024 --revision b20da69d9222828b8fd701210c51bc49bed0955a --local-dir <folder>`. Without `RS19_M2F` set, the code asks Hugging Face for that id.

When the RailSem19 model loads, transformers prints a list of MISSING / UNEXPECTED keys. This also happened in every tested run, and the outputs match.

Versions used for the submitted run: Python 3.12.3, torch 2.6.0+cu124, transformers 5.17.0, opencv-python-headless 5.1.0, numpy 2.5.3, safetensors 0.8.0, ftfy 6.3.1, wcwidth 0.9.6. GPU: Tesla T4. If a model, store or table is missing, the run stops with an error. Nothing falls back silently.

The run is not real time. On a T4 with nothing else on it, on_frame median is 363 ms (p95 415 ms) for the submitted code (the cleaned copy's full check ran on a shared GPU: 594 / 910 ms, not a clean timing), against a 200 ms frame interval. The RailSem19 network costs about 160 ms per picture; the Mapillary network on the whole frame cost about 263 ms.

## Environment variables

Only model locations; no variable changes a decision.

| variable | use |
|---|---|
| `HF_HOME`, `HF_HUB_OFFLINE=1` | Hugging Face cache with the Mapillary Mask2Former weights |
| `RS19_M2F` | local folder of the RailSem19 Mask2Former. Without it, the code asks Hugging Face for the id below |
| `D16_V3` | local folder of the DINOv3 ViT-S/16 model. Without it, the code asks Hugging Face for `facebook/dinov3-vits16-pretrain-lvd1689m` |
| `TORCH_HOME` | torch.hub folder with `hub/facebookresearch_dinov2_main` and `hub/checkpoints/` (dino.txt) |
| `PYTHONHASHSEED=0` | used for the submitted run |

To change a number of the track layer for one run, edit its key in `DEF` (head of `harness/variants/all30.py`); the front end's numbers are in `core/params.py`, the span detector's are arguments of `SpanMap` in `harness/variants/span38.py`. The former `A30_<KEY>` / `RS19_*` / `V30_VARIANT` / `V41J_GATE` switches were removed with the variant chain; the behaviours they turned off are listed under "Decisions since v38e".

## Models (not in this folder)

| model | id / revision | loaded from | licence |
|---|---|---|---|
| Mask2Former Swin-L, Mapillary Vistas semantic (far crop) | `facebook/mask2former-swin-large-mapillary-vistas-semantic`, Hugging Face commit 4772b6bf101d91f2534c106dc524d906aeb3c68a | `HF_HOME` | code MIT; weights trained on Mapillary Vistas (research edition CC BY-NC-SA 4.0) |
| Mask2Former Swin, fine-tuned on RailSem19 (whole frame) | `BhavanaMalla/Mask2Former_Finetuning_cityscapes_swin_railSem19_50epchs_1ptch_1024`, Hugging Face commit b20da69d9222828b8fd701210c51bc49bed0955a, `model.safetensors` SHA-256 715715f5784dd88d659c4bd551f568b82c617454ab6c9a3632b7486700f6b6c0 | `RS19_M2F` | **Non-commercial only.** The weights are trained on RailSem19, which is licensed CC BY-NC-SA 4.0, so treat them as CC BY-NC-SA 4.0. The model card states no licence of its own. Fine for this assignment; not for commercial use |
| DINOv3 ViT-S/16 | `facebook/dinov3-vits16-pretrain-lvd1689m` (gated: accept Meta's terms on Hugging Face first), `model.safetensors` SHA-256 4610ad75edef83e75afdebf162d148dc628045ea6cbb83d67d4708c709c4f91d | `D16_V3` | DINOv3 License (Meta) |
| dino.txt | torch.hub `facebookresearch/dinov2` (branch main, fetched 12 Dec 2026; `hubconf.py` SHA-256 c1f5090e78ff940b72c076d2bf9c0310d1707c946b3d10e2d6f2b0bdf56a6f64), entry `dinov2_vitl14_reg4_dinotxt_tet1280d20h24l`. A run loads only the vision half: `dinov2_vitl14_reg4_pretrain.pth` and `dinov2_vitl14_reg4_dinotxt_tet1280d20h24l_vision_head.pth` | `TORCH_HOME` | Apache-2.0 |

We did not fine-tune any model ourselves.

## Prepared artefacts (in this folder)

| file | size (bytes) | what it is | from which data | how made |
|---|---|---|---|---|
| `core/calibration.json` | 9,752 | camera: f x h, focal length, horizon row, vanishing column, roll, frame-to-frame horizon SD | this ride's frames and INS (label-free) | `tools/calib/` |
| `core/pitch_row_model.json` | 436 | horizon row against INS pitch | this ride (label-free) | submission scripts (`DECISIONS.md`) |
| `core/band_width.json` | 437 | rail-band width model of the segmenter (camera-mount drift tracker) | this ride (label-free) | submission scripts (`DECISIONS.md`) |
| `core/horizon_drift.json` | 231 | reference of the mount-drift tracker | this ride (label-free) | submission scripts (`DECISIONS.md`) |
| `core/anchor.json` | 211 | anchor of the track axis | ride frames 0-449 (label-free) | submission scripts (`DECISIONS.md`) |
| `rail_models/mdino_switch.npz` | 2,460,931 | v42p switch scorer: a 4-layer transformer (d 192, fp16 weights) that reconstructs DINOv3 ViT-S/16 patch features of a 4 x 5-patch window between the rails from a 2-patch ring. It also holds the clear-track normalisation (mean / spread per range bin and column), the q99 level and the threshold 0.0411 | the clear track of the external DEV recordings (camera-simulated packages of rg05 rg60 rgs29 rg11 rg12 rg13 rg14 rg46 rg48 rg54 rg55 rg57). Never HELD, never this ride. Threshold: equal-error point of objects-at-switch vs empty-switch samples of the LORO recordings, each scored by a fold model that never saw it | night_b `exp/mdino` `eval/harness/mdino_final.py` (study `mdino2.py`, `mdino_cc.py`; `runs/night2/o_mdino*.md`); 2500 steps x 256 masked windows, AdamW 3e-4, settings fixed by reasoning |
| `rail_models/rs19_band_width.json` | 838 | the RailSem19 segmenter's own rail-band width: W = 1.592 m plus a constant mask-edge width c_px = 10.3 px. v41j reads c_px as `EDGE_PX` | this ride, frames 0-449, every 3rd frame (150 frames). Label-free: no labels, no evaluate.py | made the same way as `core/band_width.json`: the solution's band follower (rail score >= 128) on RailSem19's output, rows at about 40-350 m, w(v) = f W / Z + c fitted per frame, median over frames. Script `eval/rail_models/rs19_band_width.py` (development branch `exp/v41j`) |
| `core/far25.json` | 534 | far crop: crop constants, person level 0.0029 for echoes nearer than 400 m | 'FAR set DEV half' (includes ride frames) | `eval/v25_make_table.py`. Beyond 400 m the level is `FAR_T` = 0.025 (all30), the level that 5 % of external person-free crops exceed (RailGoerl24 DEV) |
| `harness/out/step18/store18_v3.npz` | 2,289,699 | k-NN store: 3,304 DINOv3 ViT-S/16 region embeddings (384-d) with 7 thing and 9 not-a-thing classes | 13 RailGoerl24 DEV recordings (05a, 05c, 11, 12, 13, 14, 46, 48, 54, 55, 57a, 60, s29). No ride picture, no HELD recording | `dino18.py store` (development branch, RESULTS.md step 18) |
| `harness/out/step18/llr18_v3.json` | 824 | strip-region evidence: LLR = 8.08 x k-NN 'thing' share - 5.73 | the same DEV recordings, place left out | logistic fit |
| `harness/out/step30/dtxt_text.npz` | 223,168 | text embeddings of the 27 naming prompts (14 names, 13 backgrounds) and the model temperature | no data: the prompts run through dino.txt's text tower | the `DTXT_FULL=1` branch of `variants/dtxt30.py` at commit 3262eaf (removed from this cleaned copy): `encode_text` of the prompts, normalised, and `logit_scale.exp()`. Scores are identical to the full model |
| `harness/out/step39/namemap_levels.json` | 3,617 | per-name levels of dino.txt's patch map, for the name check | external nothing-there pictures (RailGoerl24 DEV, recordings 54 and 55) | `namemap.py levels` (branch exp/name-verify, step 39) |

Numbers that are not files:

- The track layer's `DEF` (head of `all30.py`). Each number is marked reasoned, external or calibration.
- The span detector's arguments (head of `SpanMap` in `span38.py`): 5 m cells, +10 % width, 6 looks, MERGED 1.5, JUMP_LO 1.25, LONG 100 m. They are reasoned and were checked on the tuning places; nothing was fitted.
- The camera-only gate (`fix_v41i.py`): N = 5 pictures, ZMIN = 28 m.

The by-eye switch labels are not loaded by a run.

## Decisions since v38e

Each line names the behaviour (its former switch name), what it does, and what it was set on. All are fixed on in this code. Nothing here was fitted to labels or to evaluate.py.

- **v38f `swword` / `onsw`** (off in v41j, where `sw2` replaces them). `swword` gives `switch (nothing seen)` after a close, clear look shows nothing (150 m, 4 of 5 pictures). `onsw` gives `object on switch` when a strip region with k-NN LLR > 0 holds on 3 of 5 pictures. Set on: reasoned (the words do not change the confidence).
- **v38i `foot='soft'`.** A camera body is shared among the visible echoes in proportion to w = exp(-0.5 (dZ / sigma)^2), with sigma = max(5 m, 2 Z^2 / F). Set on: camera geometry (2 rows of foot-row error) and the 5 m scoring gate; reasoned. `FOOT_P` = 1 (the user's option p, w^p / sum w^p; 2 was not run).
- **v41j hybrid segmenter** (RailSem19 on the whole frame, Mapillary in the far crop, RailSem19 'human' is no person piece of the whole frame). Set on: the comparison on the ride's live runs v41e / v41h / v41h2 (RailSem19 everywhere put 'person' on the tripod; the far crop stays Mapillary). The tuning place is the ride; the externals were not run with it.
- **`EDGE_PX` = 10.3 px.** Before the infrastructure map turns the band width into metres, it subtracts RailSem19's constant mask-edge width. Set on: `rs19_band_width.json` (label-free measurement on ride frames 0-449).
- **`foot_route`.** A candidate whose foot range is within sigma of a listed echo never opens a camera-only track. Set on: reasoned (the same sigma as the foot sharing).
- **Camera-only gate, 5 pictures / 28 m.** Set on: the scoring's 1 s continuity gap at 5 fps, and the calibrated bottom image row.
- **`sw2`.** An echo at a switch gets exactly two words. It is `object on switch` once a detection above its detector's external level (far peak `SW2_FAR` = 0.025) is foot-matched (raw w >= 0.5) on 3 of the last 5 pictures, and `empty switch` otherwise. Words only move forward; the confidence does not change. Set on: the user's rule (14 Dec); the levels are external levels already in use.
- **`hconf`.** A RailSem19 'human' piece counts as a person body only if the far crop's Mapillary person map confirms it. The confirmation is a far peak above `HC_FAR` = 0.025 within the foot sigma that also meets the seg/far column rule, in this picture or the previous one, or a far-map value above 0.025 inside the piece. Nearer than `HC_ZMIN` = 200 m a piece never counts. Set on: the far crop's external level and its 200 m lower limit. No RailSem19 external level was measured, which is a known gap.
- **`hole_rails`.** A camera-only hole must cut both running rails: the RailSem19 rail-head class is below 0.5 at +-`RAIL_HALF_M` = 0.7535 m on half of its foot rows. Set on: standard gauge (1.435 m) and a 72 mm rail head; reasoned.
- **`span_edge`.** The switch span map also subtracts `EDGE_PX` from the band width. Set on: the same label-free artefact.

## Provenance

The code is v41j round 2 from the development branch `exp/v41j`, commit 43371e2, as packaged in commit 3262eaf, then cleaned
(branch `clean/solution`): the variant chain (v41j -> v38i -> v38f -> v38e -> compose -> v29 -> base) was folded into `perception.py`
and `all30.DEF`; branches of the track layer that the final settings never take, the development and cache options, the side file, the
study modules (naming, region, highlight, veto, forks, conf7, dinotxt16, namemap_tables) and the front end's own rows (beliefs,
camera-only tracks, OSM map, assignment) that the track layer threw away were removed. The rows did not change (full-ride SHA-256
above). No number was changed.
