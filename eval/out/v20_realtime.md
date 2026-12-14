# v20: real-time candidate (v17d without the wrong person labels)

Candidate, not the submission (the submission stays v16, `results.csv` sha256 77488373...). Pre-registration:
`eval/out/v20_realtime_prereg.md` (committed before solution_v20/ existed). `evaluate.py` was not read or run.

## Diagnosis: where v17d's 33 wrong 'person' rows come from

- **Which rows.** All 33 are `r0`, the tripod's radar object, frames 547-579 (109.4-115.8 s, 363 -> 309 m), class
  `person` at 0.33-0.45. v16 reports the same object in the same frames as `obstacle` at 0.26-0.32. No turnout, no
  phantom.
- **Mechanism (also in v16).** The tripod stands 55 m behind person_far and 80 m behind person_near on the same track.
  At 300-360 m their foot rows are 5-8 px apart, inside the 10 px foot-row tolerance, so the persons' blobs are
  candidates of the tripod's object. When a person gets no blob or a person's blob is cut at the legs, the exclusive
  assignment gives a person's blob to the tripod (frame 547: person_near's blob costs 0.62 for the tripod, 0.70 for
  person_near; frames 552 and 564: both blobs are cut at the legs and their foot rows sit on the tripod's ground row).
  The tripod itself is hidden behind the persons. v16 has the same misassignment in frames 546 and 552; its person
  evidence peaked at 1.90 against the threshold 2.0. v16's 0 was a 0.1 log-odds margin.
- **What tips it in v17d: the crop, not fp16.** CPU re-segmentation (fp32) of the same frames: full frame with the
  processor's resize, full frame with v17d's torch resize, and crop 192 with the processor's resize give person_near's
  blob at frame 547 to person_near, person_near and the tripod. The crop shifts Swin's 384 px stage-4 windows by half a
  window and changes the padding; the persons' blob extents change by 1-2 px, one or two more frames are
  misassigned, the tripod's person evidence passes 2.0 and its confidence 0.3 (misassigned blobs also count as camera
  presence), and the evidence then decays for ~11-15 frames with nothing new: most of the 33 rows are that tail.
- **Reproduction on the CPU.** v17d's code on the v16 dev cache gives rows byte-identical to v16's `results.csv`. With
  the crop segmentation computed on the CPU for frames 0-79 and 380-599 (v16 cache elsewhere) it gives 2012 rows (live:
  2012), first person rows 431.6 / 427.4 m (live: identical) and 26 person rows on the tripod (live: 33).

## Change

`solution_v20/` = `solution_v17d/` + one rule (perception.py, confidence.py; DECISIONS #58). **Explaining away, class
evidence only:** a person-labelled blob is person evidence for an object only if nearer objects already resolved as
persons (reported class at the previous frame, snapshotted) cannot account for all the person blobs in its gate:
with B the person blobs among its gate candidates and N the confirmed nearer resolved persons whose gate holds one of
B, if |B| <= |N| the frame's person step is 0 instead of +1. Confidence, ranges, rows: unchanged. No new parameter.

Its cost was stated before the run: when only one person blob is visible at 390-430 m and person_near is already
resolved, the blob may be either person's, so person_far's person label comes later.

## Results

CPU dev checks (dev cache, not a submission mode; `eval/out/v20/`):

| run | rows | person rows not on a person | person_far first person row | other differences |
|---|---|---|---|---|
| v16 live `results.csv` | 2035 | 0 | 425.7 m | - |
| v20 on the v16 dev cache | 2035 | 0 | 388.5 m (as_person first det.) | 30 person_far rows `obstacle` instead of `person`; every other row byte-identical to v16 |
| v17d on the hybrid crop cache | 2012 | 26 | 427.4 m | - |
| v20 on the hybrid crop cache | 2012 | 0 | 387.6 m | vs v17d on the same cache: only 26 tripod rows person -> obstacle and 39 person_far rows person -> obstacle |

Causality (`SOLUTION_DIR=solution_v20 python eval/causality_check.py`, dev cache): cuts at 90 / 110 / 130 / 150 s all
IDENTICAL, PASSED (`eval/out/v20/causality_v20.txt`).

## Live run on the T4 (the confirmation)

`~/sub20` on the GPU server, 2026-12-09 22:29-22:32 UTC, `env -u PERCEPTION_SEG -u PERCEPTION_DEV python inject.py
--solution solution/perception.py`, full ride, segmenter inside on_frame, no dev cache. Started when nvidia-smi showed
no compute process (another agent's job had finished its GPU stages; its driver was still running CPU scoring,
load ~1.2 on 4 cores, `eval/out/v20/v20_live_wait.txt`). Server files: `eval/out/v20/v20_live_frozen_manifest_server.txt`
(perception.py a428271b..., confidence.py 23228be7...; the other files byte-identical to ~/sub17d except osm_map.py line
endings). Results: 2012 rows, 0 rejected, sha256 cbf4595c... (`eval/out/v20/results_v20_live.csv`, run file beside it;
local copy `runs/results_v20_live.csv`). Scored: `eval/out/v20_live/summary.md`.

| | v16 live (submitted) | v17d live | **v20 live** |
|---|---|---|---|
| on_frame median / p95 (ms) | 321.7 / 330.8 | 200.7 / 203.2 | **204.0 / 210.8** |
| rows | 2035 | 2012 | 2012 |
| person-class rows not on a person (any conf.) | 0 | 33 | **0** |
| first person row, person_near / person_far (m) | 436.6 / 425.7 | 431.6 / 427.4 | 431.6 / **372.0** |
| person_far as person, 200-400 m band | 146/146 | 146/146 | 122/146 |
| first sustained any class at conf >= 0.3, person_near / person_far (m) | 445.4 / 428.3 | 437.0 / 430.0 | 437.0 / 430.0 |
| non-hazard rows at >= 0.3 | 0 | 0 | 0 |
| all-row false alarms (s) | 16.8 | 12.2 | 12.2 |
| AUC hazard vs other | 0.919 | 0.948 | 0.948 |

Row-level (`eval/out/v20/live_*_rows.txt`): against v17d live, v20 changes the class of the 33 tripod rows and of 42
person_far rows (person -> obstacle); other differences are confidence values on the tripod (GPU non-determinism
with cuDNN autotune, as between v17d's live runs, DECISIONS #42). Against v16: person_far 41 rows and person_near 3
rows person -> obstacle, the 23 turnout_2 rows below 0.3 are gone (as in v17d), the rest are confidence values.
The live person_far label (372 m) came later than the CPU prediction (388 m): the live segmentation differs from the
CPU fp32 one.

## Pass marks (pre-registered)

| # | mark | result |
|---|---|---|
| M1 | identical to v16 except row-level differences that change no person/obstacle class on a labelled object and add no rows >= 0.3 on non-hazards | **FAIL** (as predicted): 41 person_far + 3 person_near rows person -> obstacle; no non-hazard rows added (0 at >= 0.3) |
| M2 | 0 person-class rows not on a person | **PASS** (0, every confidence) |
| M3 | on_frame median <= 210, p95 <= 220 ms, live T4, segmenter inside | **PASS** (204.0 / 210.8 ms; 3 ms slower than v17d, with another job's CPU scoring running) |
| M4 | causality check | **PASS** (4 cuts identical) |

## Honest limits

- The rule was chosen after CPU dev runs of seven candidate rules on this ride (all listed in the pre-registration
  with their counts). It has no free number, but the ride is not a held-out test of it.
- It does not fix the root ambiguity: at long range the camera cannot tell which of several objects on the same track
  a blob belongs to. It removes class evidence that a nearer person explains; the price is a later person label on a
  second person standing behind a first one (person_far live: 372 m instead of 426 m in v16, CPU dev: 388 m; its rows, ranges and
  confidences are unchanged, it is reported as `obstacle` meanwhile). Whether that trade is worth it is the owner's call:
  v17d's error was the wrong class on a real hazard (tripod) at 0.33-0.45, v20's is a late class on a real person.
- The tripod's camera presence evidence from misassigned blobs is kept (confidence 0.33-0.45 instead of v16's
  0.26-0.32 in those frames); the tripod is a hazard, so that raises a true alarm, but it is still the persons' blobs.
- The crop changes the segmentation everywhere (not byte-identical to v16); v17d live already moved person_near's
  first person row from 436.6 to 431.6 m, so mark M1 (no class change on a labelled object) cannot pass with the crop.
- 204.0 / 210.8 ms is at the 200 ms frame interval, not under it with margin (TensorRT or a faster GPU would give margin).
- Not run: the robustness suite, synthetic scenes and external sets for v20.
