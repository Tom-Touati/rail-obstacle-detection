# B1 (#96) pre-registration: OSDaR23 person recall by occlusion level

Written 2026-12-09, before running. Frozen by its sha256 in `PREREG_FROZEN.txt`.

**Measured.** Segmenter person recall on the OSDaR23 2D person boxes (unclipped), split by the dataset's occlusion
level (0-25 / 25-50 / 50-75 / 75-99 / 100 %) and by box height (0-14 / 14-30 / 30-60 / 60-120 / 120+ px). Recall is the
existing `osdar_eval.py` definition: person pixels on >= 50 % of the box rows. Nothing is changed in the solution or in
`osdar_eval.eval_seq`.

**Data.** The 11 prepared OSDaR23 sequences in `eval/external/osdar23/` (main folder, git-ignored) with their existing
segmentation (same model as the solution). Expected n = 339 unclipped person boxes (seq 1: 20, 9: 10, 13: 80, 14: 229;
seq 3 has 3 clipped boxes only). Held-out external data: nothing here was used to choose anything.

**Method.** `eval/tests/b1_osdar_occlusion.py`: one Python process per sequence (fixes audit ZA3: per-sequence output
files under `runs/tests/b1/`, the merged list written to `persons2d_all.json`).

**Pass marks (from the issue).** Report only, no pass/fail. The table must exist and state the 50-75 % recall.
Expectation written beforehand (checked, not a pass mark): recall falls as occlusion rises, i.e. the >= 14 px recall
is non-increasing from 0-25 % to 75-99 % / 100 %.

**Known limits stated now.** The occlusion levels with >= 25 % hiding come from two sequences only (13 and 14), so
level and scene are confounded; the per-sequence split will be reported.
