# Object types, vehicles, wide objects and strong radar returns (Q&A, 2026-12-09)

Scope: answers from reading `solution/` (= v16), the docs, the radar file and existing test outputs. Nothing was
changed in the solution. `evaluate.py` was not read or run. Each point is marked **[exists]** (in the code),
**[measured]** (a number from a run or the data) or **[proposed]** (not built, not tested).

## 1. Which object types can the system classify today?

- **[exists] Two output classes: `person` and `obstacle`.** Radar-backed objects start as `obstacle`. They become `person`
  only when `person_lo > 2` and p >= 0.3 (`solution/confidence.py:108-110`). `person_lo` gets +1 for each frame where the assigned blob
  is person-labelled and -1 for each frame where a non-person blob is there, and only once a 1.7 m person would be at least 14 px tall
  (`confidence.py:96-100`, `params.py:45`). Camera-only rows are always `person` (`confidence.py:162`). The submitted
  `results.csv` has only these two classes (r0 tripod: 750 rows, all `obstacle`).
- **[exists] What the segmenter offers but the solution does not use.** Mask2Former Mapillary Vistas has 65 classes
  (`tools/rails/seg_m2f/classes.json`). The code defines `ANIMAL = 1`, `BRIDGE = 16` and
  `VEHICLES = 52-62` (bicycle, boat, bus, car, caravan, motorcycle, on rails, other vehicle, trailer, truck,
  wheeled slow) at `solution/camera.py:27-29`, but never uses them. They are only "not background", so they make a generic
  `thing` blob. Bird (0) and the street furniture classes (32-51: pole, utility pole, sign, bench, trash can...) are also
  `thing`. Classes 2-18, 23-31, 36, 41, 43, 63 and 64 are **background** (`camera.py:32-33`). That list includes Barrier (5), Fence (3),
  Guard Rail (4), Wall (6), Building, Bridge and **Vegetation (30)**, so a fallen tree, branch, fence panel or barrier
  labelled that way can never become a blob.
- **[measured] The segmenter does label vehicles** (OSDaR23, read from the stored label PNGs): the construction
  vehicle (frame 0070) is "On Rails" (58), a component 261 x 198 px. The calibration clip has Car (55, 83 x 67 px) and
  Other Vehicle (59). The trains in the underground-station clip are "On Rails" components up to 758 px wide.

## 2. Why the focus on people, and what happens to a car on the rails?

- **Why people:** the scorer measures only the two surveyed people (`ASSIGNMENT.md:148-166`), and the ride holds only
  people, a tripod and two turnouts (`eval/labels/objects.json`). The plan (`STRATEGY.md:38`) did list `vehicle` and `animal`
  for the near tier. The plan check marks it as a deviation: no separate detector, Vistas person class only (`DECISIONS.md`
  plan table, "vision model" row).
- **What it would report today for a car stuck on the track [exists, by code reading; not tested]:**
  1. Radar: a still track is confirmed after 3 measured reports (`params.py:23-24`). Radar alone is capped at
     log-odds -2 + 1.0, so p is about 0.27 (`params.py:30-32`). RCS is ignored, so a car looks the same to the radar as a person.
  2. Camera, when the car is 1.5 m tall and 4.5 m broadside, centred on the track, and inside about 495 m (a 1.7 m person is at least 16 px tall there, cue tier 3 or higher):
     Car (55) is a `thing` blob. Its height ratio of about 0.9 passes, and its width of 4.5 m is under 6 m. Whether it reaches an alarm is doubtful (audit HA1): a car covers the rail band, so the cue cell is `thing|hi`, which is
     worth 0 at every range in `solution/cue_llr.json`, and inside about 176 m `thing|na` is 0 too. Untested. The class stays `obstacle`:
     `person_lo` goes down, and no `vehicle` class exists.
  3. Truck or bus broadside: a blob wider than 6 m is dropped as "structure" (`camera.py:237`). One taller than 2 x 1.7 m is not
     a candidate (`camera.py:269`). The result is radar-only at 0.27, and the "nothing seen" cue then pushes it towards the 0.16 floor
     (`perception.py:141-144`). A rail vehicle 4 m tall fails the height test in the same way.
  4. Beyond about 495 m the cue table is 0 for every cell, so the object is radar-only whatever its size.
- **Was a vehicle tested? [measured] No end-to-end test.** `eval/PRODUCTION_CONDITIONS.md:56-57` lists road and
  rail vehicles as "Not tested", and the pre-registered test 4 (car / van / truck, line 199) was never run. The
  section 5 table, lines 225-233, has pole, rock, child, beam, branch and box only. OSDaR23 vehicles were evaluated only
  as cue-at-true-range checks: every `train`/`road_vehicle` object in `15_construction_vehicle`, `1_calibration` and
  `7_approach_underground_station` has `thing = 0` (`eval/external/osdar23/*/camera_eval.json`). But their lateral to
  the ego track is unknown (`zone None`; they stand on other tracks), so this is not a hazard test. It does fit the
  filters: the construction vehicle at about 110 m is 198 px tall against about 71 px for a person (ratio about 2.8 > 2.0) and
  about 6.2 m wide (> 6 m).
- **Change [proposed]:** see section 4. Map the Vistas class of the assigned blob (majority pixels) to `vehicle`
  (54-56, 59-62), `rail_vehicle` (58), `animal` (0-1), otherwise `obstacle`, with the same forgetting vote that
  `person_lo` uses. Keep `object_id` across class changes. Evaluate on pre-registered synthetic scenes and on OSDaR23
  (details in section 4).

## 3. Big, wide objects across the track

**[exists] The blob path is built around a standing person:**
- Lateral gate on the blob **centroid**: `|lat| > 1.6 m` is dropped (`camera.py:236-237`). An object that crosses the rails
  but whose mass lies beside them (a tree with its crown off the track, a car half on the crossing) is dropped, although
  it blocks the line.
- Width gate: wider than 6 m is treated as a "structure" and dropped (`camera.py:237`). A truck broadside, a long beam or
  a tree across both tracks is dropped as if it were a bridge. There is no check of whether the blob's bottom is on the rail
  row (on the ground) or above it (a bridge).
- **Height prior, yes it penalises.** A candidate needs height / (1.7 m person height) in 0.25-2.0 (`camera.py:268-270`), so it must be about
  0.43-3.4 m tall. The assignment cost adds 2|ln ratio| (`perception.py:111`), and an unmatched object costs 1.5
  (`params.py:50`). So even with a perfect foot row, only blobs with a ratio of about 0.47-2.0 (about 0.8-3.4 m tall; the gate at `camera.py:269` caps it at 2.0) can be an
  object's primary blob (`perception.py:112`). Lower or taller blobs only attach as extra parts to an object that already
  has one (`perception.py:115-118`). A 0.15 m beam (ratio 0.09) or a 0.6 m branch is never a candidate.
- Low or flat objects are labelled "Rail Track" or background by the closed-vocabulary segmenter. A hole in the rail band with
  no blob gives 0 llr (`none|hi` = 0 in every tier of `cue_llr.json`).

**[measured] Production tests** (`eval/PRODUCTION_CONDITIONS.md:225-233`, synthetic pastes on the ride, one placement
each). Beam 0.15 x 3 m across the track, branch 0.6 x 2.5 m and box 0.2 m, each with the weak radar track T4: first row 88-90 m,
**alarm never**, coverage 0.00. Pole / beam with no radar: never. Pole 2 m (strong radar T0): alarm only at 50 m.
These scenes do not separate the height gate from the segmenter absorbing the object. Test 5 (PRODUCTION_CONDITIONS line 200),
which would measure the share of Rail Track pixels, was not run.

**[proposed] A size-agnostic "corridor blocker" candidate** next to the person candidate:
- Keep a blob if its pixel extent **overlaps** the corridor at its bottom row, instead of testing its centroid.
- Accept it if its bottom row matches the radar range (or, without radar, if it sits on the followed rail band), with no upper ratio limit and a floor of about 0.2 m
  (about 1 px at 4655 px / 1000 m: bounded by resolution, not by a prior).
- Use the structure veto only when the blob's bottom row is above the rail row at that range by more than the clearance
  (a bridge), or when the class is Bridge or Building at that spot. Not on width alone.
- Add Vegetation, Fence, Barrier and Guard Rail pixels that lie **inside** the followed rail band (the band continues
  beyond them) as an "occluded rail" cue. Vegetation standing on the band is a fallen tree, not scenery.

## 4. Big objects first, RCS, OSM and a large-object path

- **The plan [exists, docs].** `STRATEGY.md:13-15` step 3, "Clear big structures", is about *lowering*
  confidence for strong returns above the rail row (bridge, gantry). It adds that "Large obstacles such as vehicles are visible
  from far away and stay obstacles", but no build step detects them first. The literature review recommended RCS mean and
  dB variation as weak likelihood terms (`research/literature_review.md:256`). The plan check says "clear big structures
  early: no radar track on the bridge in this ride" (`DECISIONS.md` plan table). So big objects were **not** handled first.
- **RCS use [exists]:** stored per measurement (`tracking.py:124`). `Track.rcs_stats()` (`tracking.py:96-98`) is
  **never called**. RCS is used nowhere in the decision. The reason is DECISIONS #6: turnout T2 has the persons' RCS, so
  radar cannot separate them. No high-RCS handling exists.
- **Ride RCS [measured, `radar.json`, unique measurements]:**

| track | object | meas. | range seen (m) | median RCS (dBsm) | >400 m median | causal median after 5 / 10 meas. |
|---|---|---|---|---|---|---|
| T0 | surveying tripod on the track | 183 | 1176-93 | **21.6** | 21.8 | 18.0 / 25.8 |
| T1 | far person | 91 | 960-362 | 2.9 | 3.8 | 4.3 / 4.8 |
| T3 | near person | 137 | 816-13 | 3.9 | 2.7 | 6.5 / 1.6 |
| T2 | turnout 2 | 127 | 806-2 | 2.9 | 2.4 | 1.6 / 2.0 |
| T4 | turnout 1 | 18 | 109-2 | -4.8 | - | -7.0 / -9.2 |

  Persons and T2 are at about 3 dBsm, as stated. T4 is weaker. The tripod is about 18-20 dB stronger and is the
  farthest track (1176 m). The spread of single reports is 10-13 dB per track, so a single report says little and the
  median of about 5 reports separates these tracks. **This is n = 1.** A high RCS here comes from a small metal tripod (probably its
  prism or legs), not a big object: **high RCS means strongly reflecting, not big.** Literature ranges: vehicles average about
  7 dBsm oblique, 10-20 dBsm at cardinal aspects, trucks -10 to 30; persons about -10 to +3 (`literature_review.md:161-163`).
  So a car can also look weak.
- **What the high-RCS tripod gets today [measured, submitted results.csv]:** rows from 1166 m, all `obstacle`, median
  confidence 0.26 / 0.25 / 0.22 at 900-1200 / 700-900 / 400-700 m. Its p is at least 0.3 in 7 of 174 rows beyond 900 m and in 0 of 320 rows at 400-900 m.
  An alarm comes only at 100-200 m (85/85 rows). It is treated exactly like the 3 dBsm tracks.

**[proposed] Strong-return path (one change, pre-registered before any run):**
1. **Radar strength term.** Once a track has at least 5 measured reports, take the causal median RCS (already in `rcs_stats`). If it is at least
   **10 dBsm**, add +1.0 log-odds and raise the radar cap so that radar alone reaches about p = 0.5 (a caution that is not yet an alarm). The 10 dBsm
   was chosen with the ride's RCS table in view (audit HA2), and the literature puts cars nearer 7 dBsm, so it is not
   independent of the ride; fix it from external radar data before any run, and report 5 / 7 / 10 / 15 dBsm as sensitivity. The rule is a likelihood term, not a class.
2. **OSM exclusion.** No boost within the existing gate of a mapped structure (`perception.py:100`). Extend
   `osm_infra.json` from 3 bridges to level crossings, signal gantries and overhead lines. Note that this ride's OSM has no
   crossings or signals (DECISIONS #35), and a mapped level crossing is exactly where cars stop, so a crossing should *raise*
   attention for a blocker rather than explain it away.
3. **Camera size check** when the range is in view: the corridor-blocker candidate from section 3. A strong track with a large
   on-track blob becomes an alarm and gets the class from section 2. A strong track whose blob bottom sits above the rail row is a structure, so it is
   demoted. A strong track with no blob keeps the radar-only caution (the camera cannot clear a 20 dBsm return it cannot see).
4. **Evaluation without tuning on the ride.** Write the threshold, increments and pass bars into DECISIONS before running.
   (a) Run the pre-registered PRODUCTION_CONDITIONS tests 4 and 5: car, van and truck broadside at 500 / 700 m, tree trunk
   across both rails, beam, with drawn objects on radar transplanted from T0 (strong) and T2/T4 (weak). Pass bars as
   written: first alarm at 300 m or more, coverage 0-400 m of at least 0.9. Add off-centre placements, so the object crosses the rail but its centroid is
   beside it. (b) False alarms: rerun the ride's people (no change allowed) and the radar-phantom check with a phantom that
   copies T0's RCS. A strong phantom is the main risk of this path: report its alarm seconds. (c) OSDaR23: on-corridor
   vehicles must reach `candidates()`, and the trains and cars on other tracks must stay off the corridor (false corridor rate).
   (d) Report the result at a threshold of 5 / 10 / 15 dBsm as a sensitivity check, without choosing among them on the ride. The tripod is in-sample and is
   a sanity check only.
