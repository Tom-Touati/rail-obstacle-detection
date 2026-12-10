# Blob study and noise-aware blob gate (v22): summary

Written 2026-12-10. Issues #70, #145, #160; follows PR #186. Protocol frozen in `eval/out/blob_study_prereg.md`
(SHA-256 in `blob_study_prereg.FROZEN.txt`; amendment A1 in `blob_study_amendments.md`). `evaluate.py` was not read or run.
`solution/`, `solution_v16/`, `results.csv` and the submission are unchanged. GPU used: 0 h (no new segmentation; the suite ran on
the server's CPU).

## Part A (analysis): `blob_study_partA.md`, tables in `blob_study_partA_tables.md`

* The ride's blob rate on clear queries (judged tiers, hp >= 16 px) is **1.5 %** overall, not 10-26 %. The 10-26 % of #70 is the
  ride segment with a mapped bridge ahead (S): 8.1 % at judged tiers, **20 % at tiers 3-4** (cluster interval 7-34 %).
  Turnout-type frames: 0.2 %. Truly clear frames (C\*): **0 of 6,133** (RailGoerl24 C\*: 38 of 8,316 = 0.5 %). They **agree** on truly
  clear track (difference 0.5 pp). OSDaR23 has no frame with a known width in the window, so its agreement rests on a
  substitute group (811 queries, 0.9 %): weak.
* Those S blobs are real: poles, masts, the bridge and two workers; they sit within 250 m of the labelled objects. About half is
  the labelled persons' own blob read by clear queries whose window overlaps them (post-hoc).
* Time: a blob's growth follows 1/Z (log error 0.02-0.05), but 54-68 % of blobs, persons included, last one frame at 5 Hz.
  Shape: a person blob is 0.6 m wide, 1.6 m high (w/h 0.41); a pole / sign blob is 3.0 m high, w/h 0.23. Shape separates masts from
  persons much better than time does.

## Part B: detector v22 (`solution_v22/`, `railprofile.py`)

v16 plus: (D1) a mask for every frame (failed segmentation or < 40 band rows: last good band for up to 10 frames, no camera
evidence; ride has 0 such frames; unit test with 10 % of segmentations dropped answers all 778 frames); (D2) a fixed-length
profile of 24 positions at pixel sizes 8-160 px; (D3) a local noise level per position and category (blob; person blob): neighbours
5-12 positions away, shrunk to the external clear-track rate, then a 3 s exponential moving mean and variance; (D4) a blob is
**called** only if ln(p1 / noise) >= 1, p1 being the external real-person blob rate of that pixel size (`blob_gate.json`, external
data only). If no blob can be called at that noise level, the blob / gap cell of the frame is 0. The v16 cue table is unchanged.
Shape and time persistence are analysed, not used.

## Pre-registered result: **FAIL** (R1 and S1); `blob_study_results.md`

| criterion | v16 | v22 | pass |
|---|---|---|---|
| T1 clear-track call rate <= 3 % (ride / RailGoerl24 / OSDaR23, single-frame gate) | raw 1.47 / 0.68 / 0.60 % | 0.32 / 0.47 / 0.56 % | yes (it could hardly fail) |
| T2 external persons kept (called / raw blob) >= 0.8 | - | 0.95 (1003 of 1055) | yes |
| T3 ride vs external call rate within 2 pp | - | 0.32 vs 0.47 / 0.56 % | yes |
| R1 ride alarm false-alarm frames | 0 | **4** (turnout 1, conf 0.30) | **no** |
| R2 first alarm far / near | 428.3 / 445.4 | 428.3 / 450.4 | yes |
| R3 first person label far / near | 428.3 / 438.7 | 428.3 / 438.7 | yes |
| R4 coverage 0-400 m | | equal or better | yes |
| R5 wrong person rows | 0 | 0 | yes |
| S1 suite hazards alarmed (of 289) | 178 | **170** (limit 176) | **no** |
| S2 suite false-alarm seconds | 328.8 | 307.2 | yes |
| S3 suite mean person m / S4 coverage 0-400 | 219.3 / 0.341 | 209.1 / 0.334 | yes |
| C1 causality | | PASSED | yes |
| M1 median on_frame (3 alternating runs; the added step alone 2.5 ms median, 8 ms p95) | 54.4 ms | 53.2 ms | yes |

Also: ride AUC hazard vs other rows 0.919 -> 0.819. Gated call rate with the 3 s moving statistic (diagnostic): ride 0.20 % overall,
**S frames 8.1 % -> 0.45 %**.

## Why it fails, and what the post-hoc variants show (not judged)

* The pre-registered "neutral" rule drops the **no-blob** evidence too when the local noise is high (in the ride's turnout 1 frames the
  noise level is 0.4-0.5 over all positions, p1 at tier 7 is 0.88, so ln(p1 / noise) < 1). The no-blob cell (-2.05) is what keeps a
  non-hazard radar object below 0.3 there; without it the object sits at 0.30. A Bayesian use of the noise level would give
  ln((1 - p1) / (1 - noise)) = -1.4 instead of 0.
* `keepnone` (only blobs are gated; the no-blob cell stays): ride **identical to v16** (0 false-alarm frames, AUC 0.918, same ranges);
  suite hazards alarmed 161, false-alarm seconds 242, coverage 0.305: still FAIL (S1, S4). `asnone` (a blob below the noise counts as no blob): ride the same as v16
  (AUC 0.917, tripod coverage 100-200 m 0.87). Threshold L_MIN 0.5: ride 0 false-alarm frames, AUC 0.894; 1.5: 42 frames, AUC 0.65.
  The primary threshold sits close to an edge.
* Suite losses come from synthetic scenarios A, D, F: a pasted person next to clutter fails the gate. The gate cannot be told apart from
  "an object among other objects".
* **The gate does not rescue the external table.** With v21b's external cue table plus the gate (post-hoc, ride only): false-alarm frames 59 -> 46-47, wrong
  person rows 56 -> 36-43, persons alarmed at 725-750 m. Still turnout 2: the blob that raises it is the two labelled workers 50 m
  behind it, inside the far foot-row window (+-40 % of range). That is range ambiguity of a real object, not clutter noise.
* D1 unit test (10 % of segmentations dropped): all 778 frames answered, 78 failed and 78 filled; false-alarm frames 3, wrong person rows 1.

## What this means

1. The cue-refit failure (#186) is **not** clutter noise on clear track. Truly clear track agrees between the ride and external data
   (0.0 vs 0.5 %); the ride's high rate is a short real-structure segment, and the failures at turnout 2 come from real persons inside the
   range window of a non-hazard radar object.
2. A local noise level is a sound way to carry the clear-track side across sites (T1-T3 pass; S-frame rate 8 % -> 0.5 %), but the
   neutral way of using it costs hazards in clutter and one borderline false alarm. It is not a drop-in improvement for v16.
3. Shape (height > 2.2 m, w/h < 0.3) is the strongest unused separator of masts from persons. Next step, if wanted: a tighter blob
   height gate plus the Bayesian no-blob term, pre-registered, tested on RailSem19 / more OSDaR23 for the clear side.

## Deviations and limits

* A1 (before any result was read): S before T? in type order; extra groups notTS / notTS\*; post-hoc leakage diagnostics. The
  T1 criterion proved nearly vacuous (ungated rates already <= 1.5 %); kept as frozen.
* T was meant as "turnout"; the visual check shows it also catches a parallel track far to the side (7 of 12 frames).
* The variant v22p (persistence weight) was not built; v22n was run on the ride only (0.5 and 1.5).
* The primary suite ran with the code before the `GATE_MODE` switch was added; the default path was verified byte-identical on the ride.
* The first complete run (4 false-alarm frames, 170 hazards) is the pre-registered verdict; nothing was refit or tuned after seeing it.
* v22 never touches `solution/`; adoption is the owner's decision (recommendation: do not adopt).
