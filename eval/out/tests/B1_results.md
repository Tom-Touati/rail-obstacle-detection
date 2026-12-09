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
