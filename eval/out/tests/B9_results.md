# B9 (#113) results: radar outage while the camera is degraded (night)

Pre-registration: `B9_prereg.md` (frozen before the run). Run 2026-12-09, CPU, cached segmentation, harness
`eval/tests/ride_harness.py`, v16 (mark) and v19 (reported). Numbers: `<main>/runs/tests/B9/b9_report.md`,
`b9_numbers.json`.

## Setup
Images: clean ride or the existing synthetic night package's segmentation. Radar: unchanged, or the whole sensor
silent from 106 s to 146 s after the first report (40 s). The far person's track is already shadowed from 105.4 s;
with the outage, the near person and tripod are last measured at 105.4 s too. Window: frames from 30 s after the last
measurement (135.4 s) to the end of the ride, true range >= 2 m: 124 frames for each object.

## Numbers (v16; v19 is identical in every cell)

| images | radar | far person: kept, median err, p90 abs err | near person | tripod |
|---|---|---|---|---|
| clean | ok | 124/124, -0.78 m, 0.78 m | (measured, no stale window) | (measured) |
| night | ok | 124/124, -0.78 m, 0.78 m | (measured) | (measured) |
| clean | outage | 124/124, -0.78 m, 0.78 m | 124/124, -0.38 m, 0.40 m | 124/124, 0.00 m, 0.07 m |
| **night** | **outage** | **124/124, -0.78 m, 0.78 m** | 124/124, -0.38 m, 0.40 m | 124/124, 0.00 m, 0.07 m |

## Verdict
**PASS (frozen verdict), with a limitation that leaves the question open (added 2026-12-09, audit pass 103 OA1).**
The marked cell (far person, v16, night + outage) has exactly the same numbers in all eight runs, the clean run
with working radar and day images included. The far person is already radar-stale from 105.4 s in every run, and
its range comes from the odometer, so neither the outage nor the night changes anything for it: this PASS does not
exercise the condition the issue asks about. The only objects the outage actually makes stale are the near person
and the tripod (report-only rows above, both kept with errors under 0.6 m); they are the relevant, unmarked
evidence. Original verdict text: With the radar silent and the camera at night, the far person's row is kept in all 124 frames from 30 s
of staleness on, with |range error| at most 0.78 m (mark: kept >= 95 %, p90 < 3 m). The near person and tripod
(stale through the outage) are also kept with errors under 0.6 m. On this ride the odometer carries stale objects
accurately; the range error is the same with or without night, because a stale object's range comes from the
odometer, not the camera.

## Additional numbers (post hoc, exploratory, not a mark)
Alarm level (confidence >= 0.3) in the same 124-frame window, v16: far person 124/124 and near person 124/124 in all
four cases (both confirmed by the camera earlier, so their confidence stays high); the tripod is alarmed in 85
(clean, ok) and 76 (clean, outage) frames but in **0** at night (confidence 0.16-0.25). So at night the stale tripod
stays in the output only at low confidence.

## In-sample vs held-out
In-sample: the real ride; synthetic night and synthetic outage.

## Limits
- The test speaks for this ride's INS (no INS error was simulated here; INS errors are the subject of C30, #164).
  (A quote of C30's result written before C30's results file existed was removed, audit pass 103 OA2.)
- The far person was already stale in the clean ride, so "both sensors blind" adds nothing new for it.
- STALE_DROP_S = 60 s was never reached (ride ends ~55 s after 105.4 s); a longer blind period is untested (v19's
  keep-until-passed rule would matter there).
- Synthetic night is a darkened ride with a headlight cone.

## Raw outputs scored (sha256, `<main>/runs/tests/B9/`)
```
77488373aa2d827dad891640c84624bc57ce81aac36ab47c37bed2e456d779dd *v16_clean_ok.csv
b88ce12b8fcff4e57c63378917271e293a1e27d9f543bfdccf436d6afe1e4963 *v16_clean_outage.csv
2ca6bb3af6d15b224504575978efdac15ba55c5060a9a3332a6d410ebc00f767 *v16_night_ok.csv
d43e3d114e6a690fd9d9bc4a7bcc1df4d3d2765f92b7f122b305fba4e2850000 *v16_night_outage.csv
ee677eb1317bef455b836fa83b4560264a2f85a8f1aa7f7706ceefc6eddf98da *v19_clean_ok.csv
d1405dbfb6bee8f27432bd03da1ba0cbed2993c1e8c5da3fa39120eceb02a3eb *v19_clean_outage.csv
4afa720c7387e9afd9490c8a29c67a272fa571badd45e774dab2db8a5bf3d7c8 *v19_night_ok.csv
4606301d8218a86b551961f95c62ea0cc8a8b5c2e7813a7efeb9ff50d4de47d4 *v19_night_outage.csv
780ea1bdd5c5e5a6007156f139c6e22e15d58e3aaeb1249fcec9f9c87cf3df34 *b9_numbers.json
```
