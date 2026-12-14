# Solution v41j (round 2): v38i with the hybrid segmenter

Entry point: `perception.py` (class `Perception`, no arguments, no environment variables needed). It runs the v30 all-objects pipeline (`harness/variants/all30.py`) with the v41j settings (`harness/variants/v41j.py`, built on `v38i.py` -> `v38f.py` -> `v38e.py`) on top of the camera / radar / INS core in `core/`.

What v41j changes against v38i:

- **Hybrid segmenter.** The whole frame goes through a Mask2Former fine-tuned on RailSem19 (`rail_models/rs19_seg.py`). Its classes are mapped to the Mapillary ids that the pipeline reads. The 4x far crop keeps the Mapillary Mask2Former, because it supplies the person map. RailSem19 'human' is not used as a person piece directly (`RS19_NOHUMAN=1`). It counts only where the far crop confirms it (`hconf`, below).
- **Camera-only output gate** (`rail_models/fix_v41i.py`). A row that has no radar behind it is reported only after its id has lasted 5 pictures (1 s), and only at 28 m or more (the bottom image row).
- **Track-layer changes** in `all30.py`, switched on by `v41j.py`: `EDGE_PX`, `foot_route`, `sw2`, `hconf`, `hole_rails`, `span_edge` (see "Decisions since v38e").

Folders:

- `core/`: the front end. Camera model and calibration, the Mapillary segmenter and the far crop, rail band, rail holes, INS ego motion, radar tracks.
- `harness/variants/`: the track layer and its parts. `all30.py` holds the track layer, `span38.py` the switch spans, `dino16.py` / `dino18.py` the DINOv3 strip detector and k-NN store, `dtxt30.py` / `nmap39.py` the dino.txt namer and the name check.
- `rail_models/`: the RailSem19 segmenter, the camera-only gate, and the RailSem19 band-width artefact.
- `harness/out/`: prepared files (see the artefacts table).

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

A run also writes `side.jsonl` (set the path with `LIVE_SIDE`). It has one line per picture: milliseconds per stage, plus, for each row, the context that the class does not carry (at_switch, span, evidence sums, echo id).

The run is not real time. On a T4 with nothing else on it, on_frame median is 363 ms (p95 415 ms), against a 200 ms frame interval. The RailSem19 network costs about 160 ms per picture; the Mapillary network on the whole frame cost about 263 ms.

## Environment variables

| variable | use |
|---|---|
| `HF_HOME`, `HF_HUB_OFFLINE=1` | Hugging Face cache with the Mapillary Mask2Former weights |
| `RS19_M2F` | local folder of the RailSem19 Mask2Former. Without it, the code asks Hugging Face for the id below |
| `D16_V3` | local folder of the DINOv3 ViT-S/16 model. Without it, the code asks Hugging Face for `facebook/dinov3-vits16-pretrain-lvd1689m` |
| `TORCH_HOME` | torch.hub folder with `hub/facebookresearch_dinov2_main` and `hub/checkpoints/` (dino.txt) |
| `PYTHONHASHSEED=0` | used for the submitted run |
| `LIVE_SIDE` | path of the side file (default `side.jsonl`) |
| `RS19_SAVE=<dir>` | off by default. Writes the whole-frame RailSem19 outputs of every picture to `<dir>/labels`, `rail`, `railc`, `human` (PNG, `<index:04d>_<time_ms>.png`, the `core/camera.py` cache format) from a background thread. Rows do not change |
| `V30_VARIANT` | variant module under `harness/variants/` (default `v41j`; `v38i`, `v38f` and `v38e` are its bases and still work) |
| `A30_<KEY>=<json value>` | overrides one key of `DEF` in `harness/variants/all30.py` for one run, e.g. `A30_hconf=false` |

## Switches for the meeting

Each switch changes only the named behaviour. Values are JSON.

| switch | effect |
|---|---|
| `A30_foot=false` | no soft foot sharing: a camera body offered to several visible echoes goes to each of them in full (v38f behaviour) |
| `A30_hconf=false` | no RailSem19 human confirmation: RailSem19 'human' pieces never count as person bodies. `RS19_KEEP=0` also stops keeping the 'human' mask and the rail-head map. Together with `A30_hole_rails=false A30_span_edge=false`, this gives round 1 |
| `A30_hole_rails=false` | no hole test: a camera-only rail hole no longer has to cut both running rails |
| `A30_sw2=false` | the v38i switch words come back (`object at switch`, `switch (nothing seen)`, `object on switch`) instead of `empty switch` / `object on switch`. `A30_sw2=false A30_swword=false A30_onsw=false` leaves only `object at switch` |
| `A30_span_edge=false` | the span map reads the raw band width (no `EDGE_PX` removed) |
| `A30_EDGE_PX=0` | the infrastructure map reads the raw band width too. This brings back the false far 'wedges' of v41i |
| `A30_foot_route=false` | a candidate near a listed echo may open its own camera-only track again |
| `V41J_GATE=0` | no camera-only output gate |
| `RS19_NOHUMAN=0` | RailSem19 'human' becomes a person piece of the whole frame without confirmation (v41h) |
| `RS19_HYBRID=0` | the far crop runs RailSem19 too (v41e; RailSem19 everywhere) |
| `RS19_WHOLE=0` | the Mapillary network on the whole frame again. Use it with `V30_VARIANT=v38i V41J_GATE=0` to get v38i. With v41j, the RailSem19-specific parts find no RailSem19 maps and do nothing, except `EDGE_PX`, whose value was measured for RailSem19 |
| `A30_sw_safe=false`, `A30_span_shape=false`, `A30_swname=false`, `A30_nmap=null`, `A30_BACK_N=0` | the v38e switches, unchanged (v38b behaviour at switches, first span form, v36b's words, name check off, no withdrawal) |

Every number of the track layer is a key of `DEF` in the head of `harness/variants/all30.py`, and the head says where each one was set. The span detector's numbers are arguments of `SpanMap` in `harness/variants/span38.py`.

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
| `core/band_width.json` | 437 | rail-band width model of the Mapillary segmenter | this ride (label-free) | submission scripts (`DECISIONS.md`) |
| `core/horizon_drift.json` | 231 | reference of the mount-drift tracker | this ride (label-free) | submission scripts (`DECISIONS.md`) |
| `core/anchor.json` | 211 | anchor of the track axis | ride frames 0-449 (label-free) | submission scripts (`DECISIONS.md`) |
| `rail_models/rs19_band_width.json` | 838 | the RailSem19 segmenter's own rail-band width: W = 1.592 m plus a constant mask-edge width c_px = 10.3 px. v41j reads c_px as `EDGE_PX` | this ride, frames 0-449, every 3rd frame (150 frames). Label-free: no labels, no evaluate.py | made the same way as `core/band_width.json`: the solution's band follower (rail score >= 128) on RailSem19's output, rows at about 40-350 m, w(v) = f W / Z + c fitted per frame, median over frames. Script `eval/rail_models/rs19_band_width.py` (development branch `exp/v41j`) |
| `core/far25.json` | 534 | far crop: crop constants, person level 0.0029 for echoes nearer than 400 m | 'FAR set DEV half' (includes ride frames) | `eval/v25_make_table.py`. Beyond 400 m the level is `FAR_T` = 0.025 (all30), the level that 5 % of external person-free crops exceed (RailGoerl24 DEV) |
| `core/blob_llr.json` | 580 | rail-hole layer: score steps | DEV only | `eval/v26b_fit.py`. The track layer does not use its evidence value |
| `core/cue_llr.json` | 5,080 | front end's cue table | this ride | loaded by the front end, not read by the track layer. No row depends on it |
| `core/osm_infra.json` | 1,891 | front end's map entry | this ride | loaded by the front end, not read by the track layer |
| `harness/out/step18/store18_v3.npz` | 2,289,699 | k-NN store: 3,304 DINOv3 ViT-S/16 region embeddings (384-d) with 7 thing and 9 not-a-thing classes | 13 RailGoerl24 DEV recordings (05a, 05c, 11, 12, 13, 14, 46, 48, 54, 55, 57a, 60, s29). No ride picture, no HELD recording | `dino18.py store` (development branch, RESULTS.md step 18) |
| `harness/out/step18/llr18_v3.json` | 824 | strip-region evidence: LLR = 8.08 x k-NN 'thing' share - 5.73 | the same DEV recordings, place left out | logistic fit |
| `harness/out/step30/dtxt_text.npz` | 223,168 | text embeddings of the 27 naming prompts (14 names, 13 backgrounds) and the model temperature | no data: the prompts run through dino.txt's text tower | `variants/dtxt30.py` with `DTXT_FULL=1`. Scores are identical to the full model |
| `harness/out/step39/namemap_levels.json` | 3,617 | per-name levels of dino.txt's patch map, for the name check | external nothing-there pictures (RailGoerl24 DEV, recordings 54 and 55) | `namemap.py levels` (branch exp/name-verify, step 39) |
| `harness/config.json` | 312 | harness constants read at import (not used by the live decision path) | none | hand-written |

Numbers that are not files:

- The track layer's `DEF` (head of `all30.py`). Each number is marked reasoned, external or calibration.
- The span detector's arguments (head of `SpanMap` in `span38.py`): 5 m cells, +10 % width, 6 looks, MERGED 1.5, JUMP_LO 1.25, LONG 100 m. They are reasoned and were checked on the tuning places; nothing was fitted.
- The camera-only gate (`fix_v41i.py`): N = 5 pictures, ZMIN = 28 m.

The by-eye switch labels are not loaded by a run.

## Decisions since v38e

Each line names the switch, what it does, and what it was set on. Nothing here was fitted to labels or to evaluate.py.

- **v38f `swword` / `onsw`** (off in v41j, where `sw2` replaces them). `swword` gives `switch (nothing seen)` after a close, clear look shows nothing (150 m, 4 of 5 pictures). `onsw` gives `object on switch` when a strip region with k-NN LLR > 0 holds on 3 of 5 pictures. Set on: reasoned (the words do not change the confidence).
- **v38i `foot='soft'`.** A camera body is shared among the visible echoes in proportion to w = exp(-0.5 (dZ / sigma)^2), with sigma = max(5 m, 2 Z^2 / F). Set on: camera geometry (2 rows of foot-row error) and the 5 m scoring gate; reasoned. `FOOT_P` = 1 (the user's option p, w^p / sum w^p; 2 was not run).
- **v41j hybrid segmenter** (RailSem19 on the whole frame, Mapillary in the far crop, `RS19_NOHUMAN=1`). Set on: the comparison on the ride's live runs v41e / v41h / v41h2 (RailSem19 everywhere put 'person' on the tripod; the far crop stays Mapillary). The tuning place is the ride; the externals were not run with it.
- **`EDGE_PX` = 10.3 px.** Before the infrastructure map turns the band width into metres, it subtracts RailSem19's constant mask-edge width. Set on: `rs19_band_width.json` (label-free measurement on ride frames 0-449).
- **`foot_route`.** A candidate whose foot range is within sigma of a listed echo never opens a camera-only track. Set on: reasoned (the same sigma as the foot sharing).
- **Camera-only gate, 5 pictures / 28 m.** Set on: the scoring's 1 s continuity gap at 5 fps, and the calibrated bottom image row.
- **`sw2`.** An echo at a switch gets exactly two words. It is `object on switch` once a detection above its detector's external level (far peak `SW2_FAR` = 0.025) is foot-matched (raw w >= 0.5) on 3 of the last 5 pictures, and `empty switch` otherwise. Words only move forward; the confidence does not change. Set on: the user's rule (14 Dec); the levels are external levels already in use.
- **`hconf`.** A RailSem19 'human' piece counts as a person body only if the far crop's Mapillary person map confirms it. The confirmation is a far peak above `HC_FAR` = 0.025 within the foot sigma that also meets the seg/far column rule, in this picture or the previous one, or a far-map value above 0.025 inside the piece. Nearer than `HC_ZMIN` = 200 m a piece never counts. Set on: the far crop's external level and its 200 m lower limit. No RailSem19 external level was measured, which is a known gap.
- **`hole_rails`.** A camera-only hole must cut both running rails: the RailSem19 rail-head class is below 0.5 at +-`RAIL_HALF_M` = 0.7535 m on half of its foot rows. Set on: standard gauge (1.435 m) and a 72 mm rail head; reasoned.
- **`span_edge`.** The switch span map also subtracts `EDGE_PX` from the band width. Set on: the same label-free artefact.

## Provenance

The code is v41j round 2 from the development branch `exp/v41j`, commit 43371e2. That commit's live entry `eval/harness/live/perception_v41j.py` (which wraps `perception_v41e.py` and `perception_v30.py`) was merged into one entry, `perception.py`, here, with the same defaults: `V30_VARIANT=v41j`, `RS19_HYBRID=1`, `RS19_NOHUMAN=1`, `RS19_KEEP=1`, gate on. Changes made only to package it:

- folder renames: `solution_v26` -> `core/`, `eval/harness` -> `harness/`, `eval/rail_models` -> `rail_models/`;
- `common.REPO` points to this folder;
- `D16_V3` and `RS19_M2F` have neutral defaults (the Hugging Face ids);
- one unused file was dropped from `v38e.extra_files` (that list is used only for the cache key);
- the entry got two options that are off by default: `RS19_SAVE` and `RS19_WHOLE=0`.

No decision code was changed. Every other code file and artefact is byte-identical to that commit, after these renames and with LF line endings.
