# B10 (#115) results: pastes at lower opacity (reduced plan, v16 only)

Pre-registration: `b10_prereg.md` (frozen in commit 87ae8b2, amendments 1-4; no B10 change). Scope as the owner asked on
#115: v16 only, today's render mode, opacity 0.8 and 0.6 against the existing opacity-1.0 packages. Synthetic data on the
real ride (the existing held-out scenes A, B, F, G re-rendered with fainter pastes), **not real objects**. Scored
2026-12-09T18:34Z with `eval/gpu_batch_score.py` (version of amendment 3). GPU: 8 packages, 25.3 min (17:56:14-18:21:29Z,
189-190 s each). Runs: 12 (8 new packages + the 4 existing ones on their existing segmentation), all `ok`. Hashes:
`b10_outputs.sha256`, `b10_scored_inputs.sha256`, `b10_score.json` (sha256 f0e9bb25...), `b10_g0.txt` (copy of the server's `logs/b10_g0.log`) (G0 checks), frame
and segmentation folders in `b10_input_folders.txt`.

## Verdict

| mark | result | |
|---|---|---|
| G0 frames: opacity-1.0 re-render byte-identical to the existing frames | scenA, scenF, scenG identical; **scenB differs** | **FAIL** (scenB) |
| G0 runs: v16 on the existing segmentation reproduces the existing CSV | 4 of 4 identical sha256 | PASS |
| G2 monotone (no gain > 5 % as pastes get fainter) | 18 of 20 | **FAIL** |
| G3 at 0.8 (every person that alarms at 1.0 still alarms, >= 0.85 x range and coverage) | 4 of 9 | **FAIL** |
| G4 at 0.6 (every person alarms by >= 150 m) | 3 of 10 | **FAIL** |
| G5 false alarms (<= 1.0 value + 2 s; wrong person rows <= 2 x) | 7 of 8 scene x opacity | **FAIL** (scenG at 0.8) |
| G6 restatement trigger (mean first-"person" range of A/F/G < 0.75 x the 1.0 mean) | 1.0: 170.1 m; 0.8: 192.4 m; **0.6: 0.0 m** | **triggered** |

**Restatement trigger fired:** at opacity 0.6, no person of scenes A, F and G is ever labelled a person. The frozen rule
(`b10_prereg.md`, G6) says the report's held-out synthetic table "should be restated". This batch did not edit
`REPORT.md`. What was done (2026-12-09, by the owner on PR #141, branch `docs/public-repo-fixes`): REPORT.md's held-out
synthetic table was qualified as depending on fully opaque pastes, in commits f86b639 and c507eae. That is a
qualification, not a restatement of the numbers.

## Per person (first alarm / alarm coverage 0-400 m / first "person" label)

| scene | person | opacity 1.0 | 0.8 | 0.6 |
|---|---|---|---|---|
| A | P1 | 308 m / 0.77 / 308 m | 38 m / 0.10 / 26 m | never / 0 / never |
| A | P2 (lower 60 % cropped) | 466 m / 0.07 / never | 481 m / 0.33 / 481 m | never / 0 / never |
| B | P3 (camera only) | 199 m / 0.18 / 199 m | 76 m / 0.01 / 76 m | never / 0 / never |
| B | P4 (late radar) | 160 m / 0.33 / 155 m | 76 m / 0.10 / 76 m | never / 0 / never |
| F | R1 | 196 m / 0.45 / 193 m | 443 m / 0.92 / 292 m | 440 m / 0.37 / never |
| F | R2 | 481 m / 1.00 / 347 m | 400 m / 0.68 / 275 m | never / 0 / never |
| G | G1 person | 480 m / 1.00 / 152 m | 450 m / 1.00 / 63 m | 326 m / 0.27 / never |
| G | G2 pair | 484 m / 0.60 / 159 m | 486 m / 0.60 / 114 m | 482 m / 0.16 / never |
| G | G3 front | 335 m / 0.54 / 200 m | 288 m / 0.45 / 288 m | never / 0 / never |
| G | G3 behind | never | never | never |

False alarms (seconds at >= 0.3 / person rows not on a person): A 41.6 / 99 -> 15.4 / 77 -> 0.0 / 0; B 17.8 / 89 -> 1.4 / 6
-> 0 / 0; F 0 / 54 -> 0 / 74 -> 0 / 0; G 0 / 0 -> **8.6 / 43** -> 0 / 0.

Reading: at 0.8 most persons alarm much later (P1 308 -> 38 m, P3 199 -> 76 m); at 0.6 seven of ten never alarm and none
is labelled a person. The two G2 failures are gains at 0.8 (scenA P2 and scenF R1), so the response to opacity is not
monotone. Fainter pastes cut the false alarms of scenes A and B, consistent with decision 53 (the edited images cause
those false alarms), but not of scene G: at 0.8 it gains 8.6 s under false alarm and 43 wrong person rows (from 0 and 0;
the G5 failure), so the trend is not one-way.

## G0 detail (scenB)

The opacity-1.0 re-render of scenB differs from the existing frames in 384 of 450 frames, at most 16 grey levels, only
inside the hue-shifted cut-out of P3 (the only hue-shifted paste in these scenes): about 40-60 pixels at columns 664-671,
rows 360-375 in the first frames, growing with the paste to 11,830 pixels near the end. Source: `b10_g0_scenB_diff.txt`
(per-frame maximum difference, pixel count and bounding box; the diff was re-run on the server at 18:40Z with the command
in its header; sha256 7fd6ab7b59f35eff59abc86f2de6821c0ed2a62eb6339e4d1ac6312bc26a0b34). The existing scenB package was made on 2026-12-07; the difference is most likely the
colour conversion in another OpenCV build, which was not checked. Consequence: scenB's 0.8 / 0.6 packages differ from its
1.0 baseline slightly more than by opacity alone. scenA, F and G are byte-identical, and the four baseline runs reproduce
the existing CSVs exactly. The verdicts do not depend on scenB: without it G2 is 14 of 16, G3 4 of 7, G4 3 of 8 and G5 5
of 6, all still FAIL.

## Limits

* Opacity is a compositing weight, a stand-in for low contrast, haze or partial occlusion, not a physical model.
* The realism gate G1 and the other render modes were not run (owner's reduced scope), so it is not known which opacity
  matches real people best; this test only shows how strongly the synthetic results depend on it.

## Deviations (dated)

* None beyond the reduced scope set before running (owner's comment on #115, in the pre-registration).
