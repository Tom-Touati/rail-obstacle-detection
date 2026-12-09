# B1 (#96) results: OSDaR23 person recall by occlusion level

Pre-registration: `eval/out/tests/B1_prereg.md` (sha256 in `PREREG_FROZEN.txt`). Run 2026-12-09, CPU, no GPU.

## Setup
- Script `eval/tests/b1_osdar_occlusion.py`, one process per sequence, `osdar_eval.eval_seq` unchanged, submitted
  `solution/camera.py` (v16) person classes. Existing segmentation (no re-segmentation).
- Outputs: full table `eval/out/tests/B1_table.md`; per-sequence JSON and the merged list in `runs/tests/B1/` (main
  folder, not committed); the merged 339-box list is in `runs/tests/B1/persons2d_all.json`. The run also wrote it to `eval/external/osdar23/persons2d_all.json` in the main checkout; that copy was reset to `[]` on 2026-12-09 (audit pass 100, LA3: outputs only under `runs/tests/<key>/`).
- Consistency: the pooled numbers reproduce `eval/out/osdar23_summary.md` exactly (14-30 px 0.47, 30-60 px 0.64,
  60-120 px 0.82, 120+ px 1.00; per sequence 13: 70/80, 14: 137/229, 1: 19/20, 9: 10/10).

## Numbers (recall = person pixels on >= 50 % of box rows; hits/n)

| occlusion | 14-30 px | 30-60 px | 60-120 px | 120+ px | all |
|---|---|---|---|---|---|
| 0-25 % | 0.47 (9/19) | 0.65 (98/151) | 0.98 (58/59) | 1.00 (12/12) | 0.73 (177/241) |
| 25-50 % | - | 0.95 (19/20) | 1.00 (2/2) | - | 0.95 (21/22) |
| **50-75 %** | - | 0.34 (10/29) | 0.75 (6/8) | - | **0.43 (16/37)** |
| 75-99 % | - | 0.77 (10/13) | 0.75 (12/16) | - | 0.76 (22/29) |
| 100 % | - | - | 0.00 (0/10) | - | 0.00 (0/10) |

No box is under 14 px. Per sequence: all 25-50 % and 50-75 % boxes are from sequence 14; 75-99 % is 20 boxes of
sequence 13 (recall 1.00) and 9 of sequence 14 (0.22); 100 % is sequence 13 only (0.00).

## Verdict
- Report-only mark: **met** (table exists; 50-75 % recall = 0.43, 16/37).
- Pre-written expectation "recall falls as occlusion rises": **not borne out in the pooled table** (25-50 % = 0.95 and
  75-99 % = 0.76 are above 0-25 % = 0.73). Within sequence 14 alone the order is 0.61 / 0.95 / 0.43 / 0.22 for
  0-25 / 25-50 / 50-75 / 75-99 %, so the fall holds from 50 % on in that scene but not at 25-50 %. 100 % hidden
  people are never found (0/10), as expected.

## In-sample vs held-out
Held-out external data; nothing was tuned on it.

## Limits
- Occlusion level is confounded with the scene: every box with >= 25 % hiding comes from sequences 13 and 14, and
  sequence 14's unoccluded people are mostly small (median 42 px), which lowers the 0-25 % row.
- Small n per cell (10-37 above 25 % occlusion), 10 frames per sequence, so frames of one person are correlated.
- Segmenter-level recall only; whether the camera stage then turns a found blob into a correct range is not tested.
- The occlusion label is the annotators' estimate.

## Raw outputs scored (sha256, files under `<main>/runs/tests/B1/`, added 2026-12-09 for audit pass 101 MA3)

```
20d249ebdf6dd0ca4b06bc328ee953dfd59517f0fbeb53bafb5fb7fcf8d224be *13_station_ohlsdorf_13.1.camera_eval.json
5c9655068f3d446a073a0d3e5ef53ad1a815ecbe696a61a63e8e82b137e49100 *14_signals_station_14.1.camera_eval.json
bc8c867f8bab00c3be670d8d9332bf755aa24100e55043c49ef9f3206643933d *15_construction_vehicle_15.1.camera_eval.json
b404d11ba3af3a0fe47b86962014cd4b79ac7c797650e306a4b4d2695c2293ae *16_under_bridge_16.1.camera_eval.json
6f0dbc11a256fa86d9226375dca0ff36aa5168f2213b8aadb0d31d39817c29b8 *18_vegetation_switch_18.1.camera_eval.json
e87012b671229762f91511b10ecac022268f65ec7ee97f498eb75387e3375198 *19_vegetation_curve_19.1.camera_eval.json
e22e558bc95bd7a8f6a0abc9dfc108a45f56bd56096ca581233aa370e3e18960 *1_calibration_1.1.camera_eval.json
0d12eb074da88a48b6fbc6ccd13273e78379d4224425661a8e4d5fef4057c331 *20_vegetation_squirrel_20.1.camera_eval.json
aaaa4e4e8332bc104c06f610754a87ddeae0d7162ce2b1e24ea6920597d1938b *3_fire_site_3.2.camera_eval.json
4326c658f90ac25082c5b371dc94b7a783b5daa0946aa6aed5b75d77c2314519 *7_approach_underground_station_7.1.camera_eval.json
ad66307ad6c7b7e6f221ba512b49c5f12d818cb7771037c82b3979ee6830b46b *9_station_ruebenkamp_9.1.camera_eval.json
f25c31f9f3efb39a7c35f2f65cd3bf92e41fffae08e14e0b4a4b2a984301a762 *persons2d_all.json
820a5ff29eaed1bb05d3498fbc84423068856d493928c26e00647c97451bd90c *b1_table.md
```
