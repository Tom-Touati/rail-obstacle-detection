# B6 (#107) results: a person emerging from behind a mast

Pre-registration: `b6_prereg.md` (frozen in commit 87ae8b2, amendments 1-4; no B6 change). Synthetic data on the real
ride (pasted person appearing beside a drawn 0.3 m mast and walking onto the track in 3 s; radar transplanted with a late
start), **not real objects**. Scored 2026-12-09T17:52Z with `eval/gpu_batch_score.py` (version of amendment 3). GPU: 2
packages, 12.6 min (17:22:29-17:35:06Z; 438 s and 320 s, slower than usual because the CPU was shared with the B12 runs).
Runs: 12 (v16, v18, v19 x 4 packages), all `ok`. Hashes: `b6_outputs.sha256`, `b6_scored_inputs.sha256`, `b6_score.json`
(sha256 7b16ecf9...), frame and segmentation folders in `b6_input_folders.txt`.

**v16, v18 and v19 gave identical numbers.**

## Verdict

| mark | result | |
|---|---|---|
| M1 first alarm >= 100 m, main radar variant (weak turnout-1 pattern T4), 4 persons | 3 of 4 | **FAIL** |

## Detail

| package | person | appears at | walks | first alarm (T4, main) | pass | first radar report after appearing (T4) | first alarm (T2, secondary) |
|---|---|---|---|---|---|---|---|
| b6_a | person_a, s 520 | 150 m | +2.0 -> +0.3 m | 124.1 m | yes | 4.6 s | 114.1 m |
| b6_a | person_b, s 760 | 300 m | +2.0 -> +0.3 m | 248.1 m | yes | 23.0 s | 261.5 m |
| b6_b | person_b, s 520 | 300 m | -2.0 -> -0.3 m | 226.8 m | yes | 22.4 s | 233.5 m |
| b6_b | person_a, s 760 | 150 m | -2.0 -> -0.3 m | **83.3 m** | **no** | 6.0 s | 83.3 m |

In every case the first row is already an alarm and is already labelled a person (first row = first row >= 0.16 = first
alarm = first "person" label). Traced from the `object_id` and `sources` of the first alarm row in each v16 CSV: in the
three passing T4 cases it is a camera-only object (`c0` / `c2`, sources `camera`, confidence 0.60), before any radar
report; in the failing case the first alarm row that the scoring gate matches is the person's radar track (`r71`,
sources `radar+camera`, 0.877, reported at 83.6 m, true range 83.3 m). The camera-only path did report that person earlier: object `c6`, class person,
confidence 0.60, from a true range of about 102 m (frames at 101.8, 100.1, 98.4, 96.7, 95.0 m), but with a range 8-9 m too
far (reported 111.0-103.4 m), outside the max(5 m, 3 %) gate, so those rows do not count for the person. Under the frozen
mark the case still fails (83.3 m < 100 m); with a gate-free reading the camera alarmed at about 102 m. In the T2 variant
every first alarm is the radar track (`radar+camera`). Why `c6`'s range is 8-9 m long was not analysed. The person appearing 150 m
ahead on the left, at s = 760, is alarmed only at 83 m, about 8 s after it appeared, inside the 100 m braking distance;
the same scene on the right at s = 520 is alarmed at 124 m. The radar pattern (T4 or T2) changes the first alarm by at
most 13 m and does not rescue the failing case.

## Limits

* Synthetic: two cut-outs, a drawn mast, a linear 3 s walk; one appearance side per placement, so side and position (s)
  are confounded in the failing case; the cause was not analysed.
* The 100 m mark is the issue's braking distance at about 8.5 m/s with margin, not a measured braking curve.

## Deviations (dated)

* None for B6.
