# B12 (#119) results: camera-visible obstacle at a mapped bridge

Pre-registration: `b12_prereg.md` (frozen in commit 87ae8b2, amendments 1-4; no B12 change). Synthetic data on the real
ride (pasted person / drawn 0.6 m block, transplanted radar; fictitious bridges added to the map at 600 / 800 m),
**not real objects**. Scored 2026-12-09T17:49Z with `eval/gpu_batch_score.py` (version of amendment 3). GPU: 3 packages,
13.8 min (17:07:39-17:21:29Z). Runs: 54 (v16, v18, v19 x map / nomap / fakemap x 6 packages), all `ok`. Hashes:
`b12_outputs.sha256` (raw CSVs, server), `b12_scored_inputs.sha256`, `b12_score.json` (sha256 587be88a...), frame and
segmentation folders in `b12_input_folders.txt`.

## Verdict

| version | M1 first alarm at the structure >= clear track (12 cases) | M2 rows >= 0.9 x clear track (12) | M3 first alarm >= 100 m (12) | B12 |
|---|---|---|---|---|
| v16 (submitted) | 0 / 12 | **0 / 12** | 8 / 12 | **FAIL** |
| v18 (A1 fix) | 0 / 12 | 12 / 12 | 8 / 12 | **FAIL** |
| v19 defaults | 0 / 12 | 12 / 12 | 8 / 12 | **FAIL** (identical to v18) |

## Detail (radar variants T2 / T0 gave the same alarm ranges and row counts; condition = fakemap for 600 / 800 m, shipped map for the real bridge)

| object | where | first alarm at the structure | clear track (nomap) | rows v16 / v18-v19 / clear track |
|---|---|---|---|---|
| person | fictitious bridge, 600 m | 308.4 m | 311.8 m | 191 / 368 / 368 |
| block 0.6 m | fictitious bridge, 800 m | 463.0 m | 474.8 m | 88 / 450 / 450 |
| person | real mapped bridge, 1096.3 m | 317.6 m | 379.2 m | 136-137 / 459-460 / 459-460 |
| block 0.6 m | real mapped bridge, 1096.3 m | **never** | 367.5 m | 6 / 459-460 / 459-460 |

Reading:

* **M2 (the whole report is not lost):** v16 drops most rows of a visible object at a mapped structure: the block at the
  real bridge keeps 6 of 459 rows, the person 136 of 459. v18 (keep the 0.16 floor at mapped structures) and v19 keep
  every row. This is the A1 fix doing what it is meant to do.
* **M1 (alarm no later than on clear track):** fails for every version. The 1.0 log-odds penalty delays the first alarm by
  3-12 m at the fictitious bridges and by 62 m for the person at the real bridge; the real-bridge block never alarms.
* **M3 (alarm by 100 m):** the block at the real bridge never alarms in any version (4 failing cases per version); all
  other cases alarm by 308 m or earlier.
* The shipped map changes nothing at 600 / 800 m (`map` = `nomap` there), as expected.

## Limits

* One person cut-out and one drawn block; two transplanted radar patterns, which made no difference here (the first
  alarm is set by the camera).
* The real-bridge packages use frames 250-720, where the two real persons stand 46 and 71 m beyond the bridge; rows are
  matched to the nearest labelled object, so some rows near the persons could be matched to them instead.
* The fictitious bridges are points added to the OpenStreetMap file, not real structures in the image.

## Deviations (dated)

* None for B12.
