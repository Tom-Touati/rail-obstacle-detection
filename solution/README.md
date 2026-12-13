# Solution v38e

Entry point: `perception.py` (class `Perception`, no arguments). It runs the v30 all-objects pipeline (`harness/variants/all30.py`) with the v38e settings (`harness/variants/v38e.py`) on top of the camera / radar / INS core in `core/`.

- `core/`: the front end. Camera model and calibration, Mask2Former segmenter and far crop, rail band, rail holes, INS ego motion, radar tracks.
- `harness/variants/`: the track layer and its parts. `all30.py` holds the track layer, `span38.py` the switch spans, `dino16.py` / `dino18.py` the DINOv3 strip detector and k-NN store, `dtxt30.py` / `nmap39.py` the dino.txt namer and the name check.
- `harness/out/`: prepared files (table below).

## How to run

From the assignment package folder (`frames/`, `frames.csv`, `ins.csv`, `radar.json`, `inject.py`):

```
export HF_HOME=<Hugging Face cache holding facebook/mask2former-swin-large-mapillary-vistas-semantic>  HF_HUB_OFFLINE=1
export D16_V3=<local folder of facebook/dinov3-vits16-pretrain-lvd1689m>    # gated model, Meta's DINOv3 licence
export TORCH_HOME=<folder whose hub/ holds facebookresearch_dinov2_main and checkpoints/ with the dino.txt weights>
export PYTHONPATH=<folder with ftfy 6.3.1 and wcwidth 0.9.6>                 # only if they are not installed; dino.txt's text module imports ftfy
export PYTHONHASHSEED=0
python inject.py --solution <path>/solution/perception.py --out results.csv
```

Versions used for the submitted run: Python 3.12.3, torch 2.6.0+cu124, transformers 5.17.0, opencv-python-headless 5.1.0, numpy 2.5.3, ftfy 6.3.1, wcwidth 0.9.6. GPU: Tesla T4. A missing model, store or table stops the run with an error. Nothing falls back silently.

A run also writes `side.jsonl` (set the path with `LIVE_SIDE`). It has one line per picture: milliseconds per stage, and for each row the context that the class does not carry (at_switch, span, evidence sums, echo id).

The run is not real time: on_frame median is about 450 ms on a free T4, against a 200 ms frame interval.

## Environment variables

| variable | use |
|---|---|
| `HF_HOME`, `HF_HUB_OFFLINE=1` | Hugging Face cache with the Mask2Former weights |
| `D16_V3` | local folder of the DINOv3 ViT-S/16 model. Without it, the code asks Hugging Face for `facebook/dinov3-vits16-pretrain-lvd1689m` |
| `TORCH_HOME` | torch.hub folder with `hub/facebookresearch_dinov2_main` and `hub/checkpoints/` (dino.txt) |
| `PYTHONHASHSEED=0` | used for the submitted run |
| `LIVE_SIDE` | path of the side file (default `side.jsonl`) |
| `V30_VARIANT` | variant module under `harness/variants/` (default `v38e`, the only one shipped) |
| `A30_<KEY>=<json value>` | overrides one key of `DEF` in `harness/variants/all30.py` for one run, e.g. `A30_BACK_N=0` |

Switches for the meeting (all `A30_*`; values are JSON):

| switch | effect |
|---|---|
| `A30_sw_safe=false` | v38b behaviour at switches: the word `switch`, falling confidence on clear looks (and the branch error) |
| `A30_span_shape=false` | first form of the span detector (no ends from the width profile's shape) |
| `A30_swname=false` | v36b's class words (no `object at switch`) |
| `A30_nmap=null` | name check off (`'swap'` is the default; `"strict"` drops an unconfirmed name) |
| `A30_p_res=true` | the withdrawal form v38d (not the submission) |
| `A30_BACK_N=0` | no withdrawal of a final word |

Every number of the track layer is a key of `DEF` in the head of `harness/variants/all30.py`, and the head says where each one was set. The span detector's numbers are arguments of `SpanMap` in `harness/variants/span38.py`.

## Models (not in this folder)

| model | id / revision | loaded from | licence |
|---|---|---|---|
| Mask2Former Swin-L, Mapillary Vistas semantic | `facebook/mask2former-swin-large-mapillary-vistas-semantic`, Hugging Face commit 4772b6bf101d91f2534c106dc524d906aeb3c68a | `HF_HOME` | code MIT; weights trained on Mapillary Vistas (research edition CC BY-NC-SA 4.0) |
| DINOv3 ViT-S/16 | `facebook/dinov3-vits16-pretrain-lvd1689m` (gated), `model.safetensors` SHA-256 4610ad75edef83e75afdebf162d148dc628045ea6cbb83d67d4708c709c4f91d | `D16_V3` | DINOv3 License (Meta) |
| dino.txt | torch.hub `facebookresearch/dinov2` (branch main, fetched 12 Dec 2026; `hubconf.py` SHA-256 c1f5090e78ff940b72c076d2bf9c0310d1707c946b3d10e2d6f2b0bdf56a6f64), entry `dinov2_vitl14_reg4_dinotxt_tet1280d20h24l`. A run loads only the vision half: `dinov2_vitl14_reg4_pretrain.pth` and `dinov2_vitl14_reg4_dinotxt_tet1280d20h24l_vision_head.pth` | `TORCH_HOME` | Apache-2.0 |

No model was fine-tuned.

## Prepared artefacts (in this folder)

| file | size (bytes) | what it is | from which data | how made |
|---|---|---|---|---|
| `core/calibration.json` | 9,752 | camera: f x h, focal length, horizon row, vanishing column, roll, frame-to-frame horizon SD | this ride's frames and INS (label-free) | `tools/calib/` |
| `core/pitch_row_model.json` | 436 | horizon row against INS pitch | this ride (label-free) | submission scripts (`DECISIONS.md`) |
| `core/band_width.json` | 437 | rail-band width model | this ride (label-free) | submission scripts (`DECISIONS.md`) |
| `core/horizon_drift.json` | 231 | reference of the mount-drift tracker | this ride (label-free) | submission scripts (`DECISIONS.md`) |
| `core/anchor.json` | 211 | anchor of the track axis | ride frames 0-449 (label-free) | submission scripts (`DECISIONS.md`) |
| `core/far25.json` | 534 | far crop: crop constants, person level 0.0029 for echoes nearer than 400 m | 'FAR set DEV half' (includes ride frames) | `eval/v25_make_table.py`. Beyond 400 m the level is `FAR_T` = 0.025 (all30), the level that 5 % of external person-free crops exceed (RailGoerl24 DEV) |
| `core/blob_llr.json` | 580 | rail-hole layer: score steps | DEV only | `eval/v26b_fit.py`. Its evidence value is not used by the track layer |
| `core/cue_llr.json` | 5,080 | front end's cue table | this ride | loaded by the front end, not read by the track layer. No row depends on it |
| `core/osm_infra.json` | 1,891 | front end's map entry | this ride | loaded by the front end, not read by the track layer |
| `harness/out/step18/store18_v3.npz` | 2,289,699 | k-NN store: 3,304 DINOv3 ViT-S/16 region embeddings (384-d) with 7 thing and 9 not-a-thing classes | 13 RailGoerl24 DEV recordings (05a, 05c, 11, 12, 13, 14, 46, 48, 54, 55, 57a, 60, s29). No ride picture, no HELD recording | `dino18.py store` (development branch, RESULTS.md step 18) |
| `harness/out/step18/llr18_v3.json` | 824 | strip-region evidence: LLR = 8.08 x k-NN 'thing' share - 5.73 | the same DEV recordings, place left out | logistic fit |
| `harness/out/step30/dtxt_text.npz` | 223,168 | text embeddings of the 27 naming prompts (14 names, 13 backgrounds) and the model temperature | no data: the prompts through dino.txt's text tower | `variants/dtxt30.py` with `DTXT_FULL=1`. Scores identical to the full model |
| `harness/out/step39/namemap_levels.json` | 3,617 | per-name levels of dino.txt's patch map, for the name check | external nothing-there pictures (RailGoerl24 DEV, recordings 54 and 55) | `namemap.py levels` (branch exp/name-verify, step 39) |
| `harness/config.json` | 312 | harness constants read at import (not used by the live decision path) | none | hand-written |

Numbers that are not files: the track layer's `DEF` (head of `all30.py`, each marked reasoned / external / calibration) and the span detector's arguments (head of `SpanMap` in `span38.py`: 5 m cells, +10 % width, 6 looks, MERGED 1.5, JUMP_LO 1.25, LONG 100 m; reasoned and looked at on the tuning places, nothing fitted). The by-eye switch labels are not loaded by a run.

## Provenance

The code is v38e from the development branch `exp/switch-span`, commit d86fff8 (`eval/harness/live/perception_v30.py` with `V30_VARIANT=v38e`). Changes made only to package it: the folder `solution_v26` is now `core/`, `eval/harness` is now `harness/`, and the entry point defaults to v38e. `common.REPO` points to this folder. `D16_V3` has a neutral default. An unused file was dropped from `v38e.extra_files` (that list is only used for the cache key). No decision code was changed.
