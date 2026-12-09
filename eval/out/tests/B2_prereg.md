# B2 (#98) pre-registration: RailGoerl24 person-behind-person recall

Written 2026-12-09, before running. Frozen by its sha256 in `PREREG_FROZEN.txt`.

**Measured.** Segmenter person recall on RailGoerl24 person boxes, for persons hidden behind a nearer person versus
isolated persons, by box height (0-14 / 14-30 / 30-60 / 60-120 / 120+ px).

- *behind*: IoU > 0 with another person box in the same frame whose bottom edge is strictly lower (nearer).
- *front*: overlaps only boxes whose bottom edge is not lower (reported for completeness).
- *isolated*: IoU = 0 with every other person box.
- Also: recall of *behind* boxes by the share of the box covered by nearer boxes (0-25 / 25-50 / 50-75 / 75-100 %).

Recall and box handling are those of `eval/external/railgoerl_eval.py` (person pixels on >= 50 % of box rows, lying:
rows or columns; truncated boxes excluded). Segmenter level only; the optional end-to-end step (two cues vs merged)
is not part of this test.

**Data.** `eval/external/railgoerl24/` (5993 frames, existing segmentation, same model as the solution). Held-out.

**Method.** `eval/tests/b2_railgoerl_behind.py`. Consistency check: the pooled per-height recall must reproduce
`eval/out/railgoerl24_summary.md` exactly (else the run is invalid and the cause is reported).

**Pass marks (from the issue).** Report only, no pass/fail: the behind vs isolated table by height exists.
Expectation written beforehand (not a pass mark): behind recall is lower than isolated recall in each height bin
with n >= 30 in both groups.

**Known limits stated now.** Box overlap is a proxy for occlusion (boxes overlap without hiding pixels, e.g. arms);
"nearer" from the bottom edge assumes flat ground and fails for lying or crouching people and truncated feet.
