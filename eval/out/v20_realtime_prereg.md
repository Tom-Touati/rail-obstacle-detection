# v20 real-time candidate: pre-registration

Written 2026-12-09 before solution_v20/ exists and before any live run of it. v20 is a candidate, not the submission
(the submission stays v16, `results.csv` sha256 77488373...).

## Goal

v17d's speed (segment only the band below resized row 192, GPU resize, fp16 mask upsampling; DECISIONS #42; live T4
200.7 / 203.2 ms median / p95) without its 33 person-class rows that are not on a person (v16: 0).

## Diagnosis (CPU only, no GPU, evaluate.py not read or run)

Done with the hindsight labels (`eval/labels/objects.json`), v16's `results.csv`, v17d's live `runs/results_v17d_live.csv`,
v16's dev-cache debug (`runs/dbg_ride16.debug.json`) and a CPU re-segmentation of frames 500-599 with v17d's own
segmenter (crop, fp32 on the CPU), plus three single-frame variants.

1. **Which rows.** All 33 rows are `r0`, the tripod's radar object, frames 547-579 (ride 109.4-115.8 s, range 363 -> 309 m),
   class `person` at confidence 0.33-0.45. v16 reports the same object in the same frames as `obstacle` at 0.26-0.32.
   No turnout and no phantom is involved; the persons' rows are not among them.
2. **Where the person evidence comes from.** The tripod stands 55 m behind person_far and 80 m behind person_near on the
   same track. At 300-360 m the three foot rows are 5-8 px apart, inside the 10 px foot-row tolerance (dominated by the
   horizon jitter), so the persons' blobs are gate candidates of the tripod's object too. In frames where one person's
   blob is short (legs not segmented) or where one person gets no blob, the exclusive assignment gives a person's blob
   to the tripod (frame 547: person_near's blob costs 0.62 for the tripod and 0.70 for person_near; frames 552 and 564:
   both persons' blobs are cut at the legs and their foot rows sit on the tripod's ground row). The tripod itself is
   hidden behind the persons and has no blob of its own in these frames.
3. **v16 has the same mechanism.** In v16 the tripod gets the persons' blobs in frames 546 and 552; its person evidence
   peaks at 1.90 against the threshold 2.0 (`person_lo > 2` and p >= 0.3), with p = 0.32 at frame 552. v16's 0 is a
   0.1 log-odds margin, not a property of the rule.
4. **What v17d changes.** The crop alone: on the CPU (fp32 throughout), full frame with the processor's resize, full
   frame with v17d's torch resize, and crop 192 with the processor's resize give, at frame 547, person_near's blob to
   person_near, to person_near, and to the tripod respectively; v17d's crop path gives it to the tripod as well. The
   resize method does not matter here and fp16 is not needed to reproduce it. The crop changes the context the model
   sees (Swin's 384 px stage-4 windows are shifted by half a window, padding differs), which changes the persons'
   blob extents by 1-2 px; that adds one or two misassigned frames (547, 564 live), lifts the tripod's person evidence
   over 2.0 and its confidence over 0.3 (the misassigned blobs also count as camera presence). The person evidence
   then decays (forgetting 0.97 / frame) for ~11-15 frames with no new evidence, which is most of the 33 rows.
   CPU check: v17d's code on the v16 dev cache gives rows byte-identical to v16's live `results.csv`; with the crop
   segmentation in frames 500-599 only it gives 25 person rows on the tripod.

## Change (the only change from solution_v17d)

**Explaining away person blobs by nearer persons (class evidence only).** When an object's assigned blob is
person-labelled, the frame counts as person evidence for that object only if the person blobs inside its gate are not
all accounted for by nearer objects already resolved as persons: let B be the person-labelled blobs among the
object's gate candidates, and N the confirmed objects nearer than it whose reported class at the previous frame was
`person` and whose gate candidates include a blob of B. If |B| <= |N| the frame's person step is 0 (no information
about the class) instead of +1. Everything else is unchanged: the camera presence evidence, the confidence, the
range, the rows reported. The rule adds no parameter and no threshold; it uses the existing gate and the existing
person resolution. The previous-frame classes are snapshotted at the start of on_frame (causal, independent of
object order).

Reason: a person blob that a nearer, already-resolved person can explain is not evidence that a farther object is a
person; at long range the foot row cannot tell them apart.

Selection is disclosed: before this file, candidate rules were tried in CPU dev runs (scratch copies, not committed)
on the v16 dev cache and on a hybrid cache (v16 cache + v17d-crop CPU segmentation for frames 500-599):

| rule (tried) | wrong person rows (v16 cache / hybrid) | person_far rows person -> obstacle vs v16 | person_far first person row |
|---|---|---|---|
| none (v17d) | 0 / 25 | 0 | 426 m |
| blob reassigned to an unmatched nearer object | 189 / - | 150 | - |
| same, nearer object must be a resolved person | 0 / 0 | 41 | - |
| class step 0 if the blob is in an unmatched nearer resolved person's gate | 0 / 0 | 40 | 373 m |
| same, and the blob's foot is closer to that person's row | 0 / 5 | 8 | 421 m |
| blob owned by the nearest expected foot row | 44 / 33 | 53 | - |
| **explaining away by count (this change)** | **0 / 0** | **30** | **388 m** |

The tried version read the previous class while the frame's loop updated it; the snapshotted version described above
gives identical rows on both caches. No threshold was tuned and no rule has a free number; the choice was made on these counts, so the ride is not a
held-out test of the rule. The live run below is the confirmation of the timing and of the crop-segmentation result.

## Expected cost (stated before the run)

At 430-390 m only one person blob is often visible while person_near is already resolved; that blob may be either
person's, so person_far's person label is expected later than in v16 (CPU dev: first person row 388 m instead of 426 m,
30 rows `obstacle` instead of `person` at the same confidence). Its rows, ranges and confidences are unchanged.

## Run

One full live ride on the T4 GPU server, as ~/sub16 and ~/sub17d were run: a fresh folder with the package files and
solution_v20/ as `solution/`, `env -u PERCEPTION_SEG -u PERCEPTION_DEV python inject.py --solution solution/perception.py`
(no --start-ms / --end-ms, segmenter inside on_frame, no dev cache), only when nvidia-smi shows no other GPU process.
Results copied back to `runs/results_v20_live.csv` (+ .run.json), scored with
`python eval/own_eval.py runs/results_v20_live.csv --tag v20_live --solution-dir solution_v20`.

## Pass marks (set by the owner, recorded before the run)

| # | mark | expected from the CPU dev runs |
|---|---|---|
| M1 | ride output identical to v16 except row-level differences that do not change any person/obstacle class on a labelled object and do not add rows at >= 0.3 on non-hazards | **FAIL expected**: person_far ~30 rows obstacle instead of person; the crop itself also moves the persons' first person rows by a few frames (v17d live: person_near 432 m vs 437 m) |
| M2 | 0 person-class rows not on a person (own_eval, every confidence) | pass |
| M3 | on_frame median <= 210 ms and p95 <= 220 ms live on the T4, segmenter inside on_frame | pass (v17d 200.7 / 203.2; the rule is a few set operations per object) |
| M4 | causality check passes (`SOLUTION_DIR=solution_v20 python eval/causality_check.py`) | pass |

Also reported, not marks: non-hazard rows at >= 0.3 (v16: 0), AUC, first sustained ranges, turnout episodes.
