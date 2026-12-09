# v18 (fix A1): keep the 0.16 radar floor at a mapped structure

Candidate only. The submission stays v16 (`solution/` = `solution_v16/`, `results.csv` unchanged).

## 1. What changed

`solution_v18/` is a copy of `solution_v16/` with one behaviour change (DECISIONS #56):

- `params.py`: `INFRA_KEEP_FLOOR = True`.
- `perception.py`, block `if ob['known_infra']:`: after the -INFRA_LLR (1.0 log-odds) map penalty,
  `if ob['confirmed'] and P.INFRA_KEEP_FLOOR: p = max(p, P.RADAR_FLOOR_P)`.

The map still removes 1.0 log-odds from a radar object at a mapped structure, but a radar-confirmed object there no
longer falls below the 0.16 floor (it did in v15/v16). Radar-only it stays at 0.16-0.28 (max 0.28), below the 0.3 alarm level.

**Scope: v18 fixes the silent drop, not the missed alarm.** A radar-only obstacle at a mapped structure is now reported
on every frame the no-map baseline reports it, but at 0.16-0.28, never at alarm level: a strong, still, radar-only
obstacle at a bridge (tripod pattern) still never alarms (0 alarm frames in v16 and v18, against 14 / 177 without the
map).

## 2. Pre-registered marks (unchanged from eval/out/map_penalty_side_effect.md, section 1)

- P1: at a mapped structure (a-B, a-F600, a-F800; donors T2 and T0), the injected object `r90` has a row in at least
  90 % of the frames in which the no-map baseline (b-*) has a row.
- P2: first-row range >= 0.9 x the baseline's.
- P3: at the controls a-Cm (and the confounded a-Cp), `r90`'s row count within 2 % of the baseline and `known_infra`
  never set.

Baseline = the v16 b-* (empty map) runs in `runs/map_penalty/summary.json` and `runs/map_penalty/out/b-*.csv` (not
rerun; the injected radar packages were rebuilt by the committed driver and all 24 are byte-identical to v16's, and the
fictitious-bridge map is identical). Reuse is valid because with an empty map `known_infra` is never set, so the new
flag is inert and v18's b-* runs would equal v16's.

Expected before running (from the arithmetic in the side-effect note): P1-P3 pass, no alarm at the structures,
turnout 2's sub-alarm rows return on the ride.

## 3. Results (CPU, dev segmentation cache, full-ride inject.py runs, 2026-12-09)

Driver `eval/map_penalty_test.py --solution-dir solution_v18 --tag v18` (committed copy of `runs/map_penalty/run.py`,
same cases, parameterised by solution directory). Outputs `runs/map_penalty_v18/` (`summary.md`, `summary.json`,
`marks.md`, `out/`, `own_eval/`; local, not committed). 11 runs: structure cases, controls, ref; all ok.

### Injected object r90

| case | v16 (map on) rows | v18 rows | baseline b-* rows | v18 first row m (baseline) | v18 frames >= 0.3 | v18 max p | known_infra frames |
|---|---|---|---|---|---|---|---|
| a-B-T2 (real bridge) | 7 | **516** | 516 | 790 (790) | 0 | 0.24 | 518 |
| a-B-T0 | 161 | **710** | 710 | 1073 (1073) | 0 | 0.28 | 706 |
| a-F600-T2 / T0 (fictitious) | 5 / 5 | **368 / 368** | 368 / 368 | 576 (576) | 0 | 0.25 | 364 |
| a-F800-T2 / T0 (fictitious) | 5 / 5 | **499 / 499** | 499 / 499 | 776 (776) | 0 | 0.26 | 496 |
| a-Cm-T2 / T0 (bridge - 50 m) | 507 / 672 | 507 / 672 | 507 / 672 | 787 / 1023 | 0 / 182 | 0.26 / 0.56 | 0 |
| a-Cp-T2 / T0 (+50 m, confounded) | 554 / 778 | 554 / 778 | 554 / 778 | 787 / 1123 | 245 / 390 | 0.98 | 0 |

Median p of r90 while confirmed at the structures: 0.16 in every range band (v16: 0.00-0.11). The control r90 rows
(time, confidence, range) are identical to v16's in all four control runs.

### Pass marks

| mark | outcome |
|---|---|
| P1 | **PASS** at all 6 structure cases: frame-set overlap 100 % (r90 has a row in every frame in which the baseline's r90 has one: 516/516, 710/710, 368/368 x2, 499/499 x2) |
| P2 | **PASS** at all 6: first row equal to the baseline (790, 1073, 576, 776 m) |
| P3 | **PASS**: controls unchanged (507, 672, 554, 778 rows, = baseline), known_infra never set |
| P4 (no mark) | alarm frames at the bridge, T2 / T0 pattern: v16 0 / 0, **v18 0 / 0**, no-map baseline **14 / 177**. Not fixed: the penalty still keeps a radar-only object at a structure below alarm (fictitious bridges: 0 in all three) |
| P5 (report only) | near / far person / tripod first alarm 444 / 427 / 1100 m in every case except the confounded a-Cp (404 m far person; 1109 m near person in Cp-T0, own_eval credits r90 to the person), as with v16 |

### Ride (dev cache) vs v16

`runs/v18_dev.csv` (`inject.py --solution solution_v18/perception.py`, 2529 rows, 0 rejected, on_frame median 177 ms,
p95 244 ms on this CPU with cached segmentation), scored by `eval/own_eval.py --solution-dir solution_v18`
(`eval/out/v18_dev/summary.md`). v16 numbers: `eval/out/v15_live/summary.md` (v16's ride output = v15's); the v16
dev-cache ref (`runs/map_penalty/out/ref.csv`) gives the same own_eval numbers. The v18 ref of the suite is
byte-identical to `runs/v18_dev.csv`.

| measure | v16 | v18 |
|---|---|---|
| rows | 2035 | 2529 (+494, all object r2 = turnout 2, all at confidence 0.16; 3 existing r2 rows changed; nothing else differs) |
| false alarm s, conf >= 0.3 | 0.0 | **0.0** |
| false alarm s, all rows | 16.8 (10.8 % of ride) | **103.4 (66.5 %)** |
| turnout 2 rows (any conf), first det. | 23 frames, 359 m | 517 frames, 791 m |
| near person first alarm / first det. (>= 0.3) | 443.7 m | 443.7 m |
| far person first alarm | 426.6 m | 426.6 m |
| tripod first alarm | 1099.8 m | 1099.8 m |
| range errors, coverage, ID switches | | identical tables |

The only ride cost is the one predicted: turnout 2 (a real mapped structure) is reported at 0.16 (below alarm) for 517
frames instead of 23, i.e. it has a row for **66.5 % of the ride** (v16: 3.0 %; 10.8 % is v16's all-rows false-alarm share, audit TA4). These rows carry `class=obstacle`,
`sources=radar+camera`, exactly like a real floored obstacle, so a consumer cannot tell them apart. Alarm-level false alarms stay 0 s; people and tripod ranges and rows are unchanged.

Marks note (review of PR 106, finding 3): the first version of `eval/map_penalty_test.py` computed P1 as a row-count
ratio (a-* rows >= 0.9 x b-* rows). It now computes the pre-registered frame overlap (time_ms sets of r90's rows in the
a-* and b-* CSVs). Re-running `marks` changed no result: the overlap is 100 % in all 6 cases, as was the count ratio
(`runs/map_penalty_v18/marks.md`; old output kept as `marks_countratio.md`).

### Scenarios A/B (synthetic, dev cache)

`inject.py` on `eval/synth/scenA` and `eval/synth/scenB` with their own segmentation caches
(`PERCEPTION_SEG=cache:eval/synth/<scen>/seg`), v16 and v18; outputs `runs/v18_scen/`. My outputs are byte-identical to
the reviewer's (`runs/review_pr106/v1*_scen*.csv`).

| scenario | v16 rows | v18 rows | v16 rows missing in v18 | rows changed | new rows | alarm rows (>= 0.3) v16 / v18 |
|---|---|---|---|---|---|---|
| A | 2285 | 2465 | 0 | 0 | 180, all r2 (turnout 2) at 0.16, `obstacle`, `radar+camera` | 443 / 443 (identical rows) |
| B | 1215 | 1476 | 0 | 0 | 261, all r2 at 0.16, `obstacle`, `radar+camera` | 211 / 211 (identical rows) |

At most 7 rows per frame in v18, so the 10-row cap drops nothing. The scenarios show the same cost as the ride and no
other change.

### Causality

`SOLUTION_DIR=solution_v18 python eval/causality_check.py` (output `runs/causality_v18.txt`): cuts at 90 / 110 / 130 /
150 s, 1228 / 1647 / 2089 / 2445 rows, all IDENTICAL. CAUSALITY CHECK PASSED.

## 4. Caveats

- In-sample: one ride, one real mapped structure ahead (the agricultural bridge beside turnout 2), two fictitious ones.
  The radar-only object is injected (a copy of turnout 2's or the tripod's report pattern), not a real obstacle.
- The marks test the radar-only case only. A camera-visible obstacle at a bridge (case c of the side-effect note)
  still needs the GPU paste test.
- The fix is arithmetic, so the outcome was predictable: P1/P2 pass by construction once the floor holds whenever the
  baseline floor holds. The test confirms the implementation, not a new estimate.
- Invariant (the strongest evidence, `solution_v18/perception.py` lines 139-149): the change only raises a local `p` to
  0.16 for a confirmed object at a mapped structure, and changes no tracker or belief state. 0.16 < 0.3, so v18 cannot
  add an alarm on any input. Rows are emitted for confirmed objects with p >= 0.15 and capped at 10 per frame by confidence
  (`perception.py:172-174`), so a v16 row can only be displaced in a frame that already has 10 rows, and only a row
  at or below 0.16 (ties at 0.16 included: v16 itself emits rows at exactly 0.16; never an alarm row); that did not
  happen on the ride or in scenarios A/B (audits TA3, UA2). Away from mapped structures v18's output equals v16's. For the
  robustness suite and stress runs, which were not rerun: rows are added at mapped structures, alarms are unchanged, and
  a v16 row could be displaced only in the 10-row case above.
- Dev cache segmentation, not the live segmenter; v16's cache and live outputs agree on the ride (same own_eval numbers).
- `evaluate.py` was not read or run.
- The all-rows false-alarm time (66.5 % of the ride with a row on turnout 2) counts a mapped, harmless structure; a
  consumer that treats every row as a hazard would see it, and the rows look like a real obstacle's. Marking
  map-explained rows (e.g. `sources=radar+camera+map`) would let a consumer filter them; that is a separate candidate,
  not this one.

## 5. Verdict

All pre-registered marks pass (P1, P2, P3); the silent drop at mapped structures found in the side-effect test is gone
for radar-only obstacles, with alarm-level false alarms still 0 s and no change to the people or tripod (ride and
scenarios A/B). It does not fix the missed alarm: a radar-only obstacle at a structure still never alarms (0 vs 14 / 177
alarm frames without the map). Cost: turnout 2 has a 0.16 row for 66.5 % of the ride (all-rows false-alarm time
16.8 -> 103.4 s), indistinguishable from a real obstacle's row. Still open on issue #68: the GPU camera-visible test at a
bridge (B12). v18 is a candidate; whether to submit it is the user's choice.
