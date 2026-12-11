# Magic numbers in the submitted solution (solution/ = solution_v16)

Written 2026-12-09 by a review agent. Read-only review: no solution file, results or report was changed, and
`evaluate.py` was not read or run. Sources: `solution/*.py`, `solution/*.json`, `eval/fit_cue_llr.py` (it makes the
cue table), `DECISIONS.md` (the "Parameter provenance" table at lines 26-58 and decisions #1-#54), `eval/out/sens.md`,
`eval/out/osdar23_summary.md`, `eval/out/railgoerl24_summary.md`, `research/literature_review.md`.

## How a value was set (column "set")

| code | meaning |
|---|---|
| **F** | fitted from this ride's data (frames, INS, radar) by a stated statistic, **without** the labelled objects (an installation property, or the "U" class in DECISIONS) |
| **P** | physics, a standard, or a cited paper |
| **H** | hand-set: a judgement, with no fitted statistic behind the number |
| **L** | tuned on this ride with the labelled objects in view (in-sample), the "L" class in DECISIONS |
| **S** | tuned on the synthetic scenarios (approximately held-out data used for tuning) |
| **X** | external data (OpenStreetMap, a pretrained model) |
| **I** | inert: defined but unused, or can never bind in the shipped configuration |

The "outside the ride?" column says whether anything **outside this ride** supports the number: an external dataset,
a paper, physics, or a statistic strong enough to stand alone. **Flag** means the number is tuned on the ride (L),
tuned on synthetic data (S), or hand-set without outside support (H), and it is active at run time. Each flagged
row proposes the evidence that would justify the number.

## 1. Run-time parameters (`solution/params.py`)

| # | name (file:line) | value | what it does | set | evidence today | outside the ride? | flag | evidence that would justify it |
|---|---|---|---|---|---|---|---|---|
| 1 | F_TIMES_H (params.py:10; calibration.json) | 10572 px·m ± 1.5 % | ground row ↔ range, v − v_h = F/Z | F | SIFT ground matches + INS travel, 716 frames, error budget in calibration.json | physics (pinhole); the method transferred to OSDaR23 after a per-vehicle recalibration (DECISIONS #43) | ok | – (for deployment: surveyed targets per vehicle, ROBUSTNESS s4) |
| 2 | F_PX (params.py:11) | 4655 px | person height in px, lateral offset | F | F/h; nominal 4253 px is 9 % lower | independent INS-pitch gain 85.9-90.7 px/deg vs 81 predicted (calibration.json) | ok | – |
| 3 | F_FOOT (params.py:12) | 10994 px·m (ballast 0.091 m below rail tops) | foot row of something standing between the rails | F | same fit, between-rail bins | physics (rail height above ballast) | ok | – |
| 4 | CAM_H (params.py:13) | 2.271 m | expected band width | F | rail spacing in the image, 716 frames | physics: gauge 1.435 m + 60E1 head 0.072 m | ok | – |
| 5 | U_VP, V_H (params.py:14-15) | 670.3, 355.3 px | vanishing point / static horizon | F | median rail-line intersection | geometry | ok | – |
| 6 | ROLL_DEG (params.py:16) | +1.01° | – | I | not used by any solution/*.py | – | inert | – |
| 7 | FRAME_LATENCY_MS (params.py:17) | 175 ms | exposure time = time_ms − 175 | F | INS pitch vs image shift lag 150-200 ms (80-85 ms with pre-smoothing; uncertain, eval/out/q_sync_geometry.md) | measured statistic only | uncertain | a camera-trigger timestamp on another ride |
| 8 | RAIL_BAND_W (params.py:19) | 1.70 m | expected width of the "Rail Track" band (track following, width cue) | P | gauge + heads + margin | band_width.json fit gives 1.658 m (2.5 % lower) | ok | – |
| 9 | RADAR_CLOCK_OFFSET_MS (params.py:22) | 0 ms | radar timestamp correction | F | residual minimum between −170 and −10 ms (DECISIONS #2) | ±500 ms tested: alarms move ≤ 21 m (radar_faults.md:9-10) | ok | – |
| 10 | CONFIRM_N (params.py:23; tracking.py:307) | 3 measured reports | radar track becomes an object | P | MathWorks TOC: **3-of-4** gives ~1 false track at Pd 0.81 (literature_review.md:49) | the citation is for a sliding 3-of-4 window; the code counts 3 **cumulative** reports with no N, so the cited false-track rate does not apply | **FLAG-H** | implement 3-of-N with the cited N, or measure the false-confirmation rate of cumulative-3 on a real radar clutter stream (OSDaR23 lists a long-range radar; RadarScenes for 77 GHz clutter) and report false tracks per km |
| 11 | STILL_SD_MAX_M (params.py:24; tracking.py:307) | 1.5 m | sd(range + odometer) over the last 15 measurements for "still" | F/H | ~4× the observed 0.26-0.40 m on 5 tracks | partly (chi-square bound on a sample sd); but it also decides that a person walking at 0.5 m/s is dropped after 9-11 s (PRODUCTION_CONDITIONS s5), which no outside evidence supports | **FLAG-H** | radar range-noise sd from the sensor datasheet, or from many still targets on OSDaR23 radar, so the bound is a quantile (e.g. 99.9 % of sd for n = 15); pedestrian speed distributions (walking 1.2-1.5 m/s, standard pedestrian-flow literature) to set a separate moving-object gate |
| 12 | STALE_AFTER_S (params.py:25) | 2.5 s | a track is stale after ~3 missed 0.8 s reports | P | report interval | physics of the report rate | ok | – |
| 13 | STALE_DROP_S (params.py:26; tracking.py:303) | 60 s | forget a stale track | **L** | chosen knowing that the far person's track goes stale from 105.7 s (DECISIONS:39); 10 s → continuity 0.772, 96 FA frames (sens.md) | none | **FLAG-L** | a static-world rule (keep until passed: range < −DROP_BEHIND_M), justified by the gap-length distribution of real tracks that are measured again after a gap (OSDaR23 radar, or many rides), set at its 99th percentile; plus the phantom stale-track false-alarm rate (radar_faults clutter: 14 s) as the cost |
| 14 | DROP_BEHIND_M (params.py:27) | 2.0 m | drop an object behind the antenna | H | low impact | geometry (sensors at the front) | ok | – |
| 15 | PRIOR_LOGODDS (params.py:30) | −2.0 (p 0.12) | prior that a still radar return on the track is an obstacle | P (qualitative) | Palmer 2020: infrastructure dominates rail radar (literature_review.md:40, 155); no number | the source is qualitative; ×0.8 → alarm FA frames 27 → 81 (sens.md) | **FLAG-H** | base rate from labelled radar data: share of still in-corridor radar tracks that are hazards vs infrastructure on OSDaR23 (radar + 3D labels), or RadarScenes static clutter; state the target operating point (false alarms per 100 km) and derive the prior |
| 16 | RADAR_LLR_PER_MEAS (params.py:31) | 0.35 per report | radar evidence growth | H | ±20 % changes nothing (sens.md) | none | **FLAG-H** (low impact) | likelihood ratio of track length for hazards vs clutter, from the same labelled radar data |
| 17 | RADAR_LLR_CAP (params.py:32) | 1.0 | radar-only confidence tops out at 0.27 | H | set so that radar alone stays below the 0.3 alarm; REPORT finding 4: **0.03 margin**, faint camera cues push radar-only objects over it | qualitative only ("radar cannot separate turnouts from persons", literature c) | **FLAG-H** (high) | measured AUC of radar-only features (RCS, track age, stillness) for hazard vs infrastructure on external labelled radar (OSDaR23; RadarScenes; Scheiner 2018-2020 RCS classification results) → the cap is the best radar-only posterior; then a real margin to the alarm level |
| 18 | STALE_DECAY_PER_S (params.py:33) | 0.01 log-odds/s | confidence decay while stale | H | "slow: a static object does not leave" | none | **FLAG-H** | the same re-measurement statistic as #13: P(object still there \| unmeasured for t s) |
| 19 | CAM_LOGODDS_MIN (params.py:34) | −4.0 | floor of camera evidence | H | "revise within a few seconds" | none | **FLAG-H** | time-to-revise requirement in metres at line speed (e.g. a verdict must be reversible within the braking distance), converted with CAM_FORGET and the measured per-frame llr |
| 20 | CAM_LOGODDS_MAX (params.py:34) | +5.0 | ceiling of camera evidence | H | same | none | **FLAG-H** | same as #19 |
| 21 | CAM_FORGET (params.py:35) | 0.97/frame (memory ~6.6 s) | forgetting of camera evidence | H | ×0.8 → FA 27 → 21, far person label 427 → 422 m (sens.md) | none; memory is in frames, so at higher speed it covers more metres | **FLAG-H** | the decorrelation length of the cue in **metres** (autocorrelation of per-frame llr vs distance travelled) on RailGoerl24 sequences and OSDaR23, set per metre, not per frame |
| 22 | INFRA_GATE_M (params.py:36) | max(8 m, 3 % of range) | radar object "explained" by a mapped structure | **L** | set with turnout T2's identity known; the one mapped structure ahead is 4.8 m from T2 (DECISIONS #35-36) | no; also 3 % mirrors the scorer's match gate | **FLAG-L** | GNSS + OSM position error distribution: OSM node accuracy vs surveyed positions (published OSM accuracy studies) plus INS/GNSS error; gate = 99 % quantile of mapped-feature-to-radar-track distance on many mapped structures (other rides, OSDaR23 with OSM) |
| 23 | INFRA_LLR (params.py:37) | 1.0 log-odds, and no floor | penalty for a map-explained radar object | **L** | drives 5.4 → 0 s under alarm on the ride (#36); one example | none | **FLAG-L** | P(hazard \| radar track at a mapped structure) / P(hazard) from labelled data at many mapped structures; a test with a person placed at a mapped structure (PRODUCTION_CONDITIONS test 10, untested) |
| 24 | KAPPA_SCALE (params.py:38) | 1.0 | sensitivity hook | I | – | – | inert | – |
| 25 | REPORT_MIN_P (params.py:39) | 0.15 | rows below are not written | H | "just above the prior"; ×1.2 → 400-700 m coverage 1.0 → 0.32 (sens.md) | none | **FLAG-H** | an explicit reporting policy (what the scorer and a driver need) plus a reliability diagram of confidence vs precision on held-out data |
| 26 | PERSON_MIN_P (params.py:40) | 0.3 | class 'person' only at ≥ 0.3 | **L** | equals the alarm level, fixed after dev results at ≥ 0.3 and ≥ 0.5 were seen (DECISIONS:78) | none | **FLAG-L** | precision of the person class vs confidence on RailGoerl24 (person / non-person objects) and the synthetic scenes |
| 27 | alarm level (REPORT s2 #4; DECISIONS #24) | 0.3 | defines "alarm" in every headline number | **L** | fixed after development results at that level had been seen | none | **FLAG-L** | a pre-registered operating point from a safety target (detection by braking distance at line speed; false alarms per hour), calibrated on held-out data |
| 28 | RADAR_FLOOR_P (params.py:41) | 0.16 | confirmed radar object never below this | P + **L/S** | motivated by the tripod (ride) and scenario P2 (#22, #32) | none | **FLAG-L** | a policy derived from #17 (best radar-only posterior) rather than "just above REPORT_MIN_P" |
| 29 | PERSON_H_M (params.py:44) | 1.7 m | expected person height | P | adult height | anthropometry (adult means ~1.6-1.8 m); note the pastes use 1.75 m (inject_synth.py:114) | ok | – |
| 30 | MIN_PERSON_PX_FOR_ID (params.py:45) | 14 px | person class only from this height | S + P | where Mask2Former person labels appeared on the fit set; Dollar 2012 | external post hoc: person recall 0.47 (OSDaR23) / 0.58 (RailGoerl24) at 14-30 px | ok (externally checked) | – |
| 31 | CORRIDOR_HALF_M (params.py:46; camera.py:237) | 1.6 m | blobs farther from the track centre are ignored | P | half gauge 0.72 m + clearance; ±20 % no change (sens.md) | standards: vehicle gauge half-width ~1.6 m; RailGoerl24: 36 % of persons at 1.6-2.5 m are put on the corridor (isolated 3.6 %) | ok | – |
| 32 | HORIZON_SD_PX (params.py:47) | 3.7 px | foot-row tolerance | F | frame-to-frame sd (calibration.json) | statistic over all frames | ok | – |
| 33 | GRADE_TOL_PX (params.py:48) | 2.0 px | extra foot-row tolerance for grade | F/**L** | "residual sd 2.4-2.9 px after the pitch model"; the 2.44 px figure is measured on the labelled persons (DECISIONS #19) | none | **FLAG-L** (low) | residual of the pitch model on the hindsight INS path only (no labels), on OSDaR23 sequences with lidar ground truth |
| 34 | UNMATCHED_COST (params.py:50) | 1.5 | cost of leaving a radar object without a blob | P + **L** | chosen with the turnout_2 case in view (#20) | none | **FLAG-L** | the assignment cost as a likelihood: −log P(no detection) with P_D per tier from RailGoerl24 recall, against −log of the foot-row misfit density |
| 35 | PITCH_ROW_A, _B (params.py:52; pitch_row_model.json) | −33.6 px, 59.8 px/deg | horizon shift with INS pitch | F (prompted by L) | fitted on the hindsight INS path, no labels, corr 0.69, n 832 | physics (train on a grade); strongest ablation (sens.md: without it 163 FA frames) | ok | the same fit on a second ride |
| 36 | LATCH_P, LATCH_HOLD_P (params.py:56-57) | 1.01 (off), 0.5 | latch | I | switched off in v16 (#40) | – | inert | – |
| 37 | band_width.json W_m, c_px (params.py:60-62) | 1.658 m, 8.216 px | band-width horizon for the drift tracker | F | frames 0-449, no labels | statistic | ok | – |
| 38 | DRIFT_REF_PX (params.py:63) | −3.63 px | clear-track offset reference | F | frames 0-449, MAD 2.32 px | statistic | ok | – |
| 39 | DRIFT_WINDOW (params.py:64) | 100 frames (~20 s) | rolling median length | H | – | none | **FLAG-H** (low) | the time scale of real mount drift (literature on online extrinsic calibration; logged mount changes) vs the 20 s it takes to react |
| 40 | DRIFT_MIN_N (params.py:65) | 30 frames | frames before any correction | H | – | none | **FLAG-H** (low) | the median's standard error: the 2.32 px is the raw MAD (eval/fit_horizon_ref.py:46, no 1.4826 factor), so sigma ≈ 3.44 px and n = 30 gives ≈ 1.2533 × 3.44 / √30 ≈ 0.8 px if frames were independent (more, since they are correlated), which justifies it if stated |
| 41 | DRIFT_DEADBAND_PX (params.py:66) | 6.0 px | ignore smaller drift corrections | F | clean ride's \|change\| ≤ 2.5 px | 2.4× the observed spread on one ride | ok (one ride) | – |
| 42 | DRIFT_GATE_PX (params.py:67) | 40 px | ignore single-frame outliers | H | – | none | **FLAG-H** (low) | the error distribution of single-frame width horizons (e.g. 5 × MAD) |
| 43 | DRIFT_BUSY_M (params.py:68) | 20-170 m | skip frames with a radar object in range | H | "it widens the band" | none | **FLAG-H** (low) | the range at which an object changes the band-width estimate, measured on the pasted scenes |

## 2. Hard-coded values in the code

| # | name (file:line) | value | what it does | set | evidence today | outside the ride? | flag | evidence that would justify it |
|---|---|---|---|---|---|---|---|---|
| 44 | camera cues only beyond (perception.py:108, 125) | z > 5 m | no cues for very near objects | H | bottom row is ~28 m ahead | geometry | ok (inert in practice) | – |
| 45 | height-misfit weight (perception.py:111) | cost = row score + **2.0**·\|log height ratio\| | blob-to-object assignment | H/**L** | part of #20, chosen with the turnout_2 case in view | none | **FLAG-L** | the log-likelihood of the height ratio on real persons and objects (RailGoerl24 box heights vs distance: sd of log height ratio), so the weight is 1/(2σ²) |
| 46 | candidates per object (perception.py:39) | 4 best | prunes the assignment search | H | runtime | – | ok (computational) | – |
| 47 | camera-only person share (perception.py:161) | person_frac ≥ 0.5 | which free blobs are person blobs | H | – | none | **FLAG-H** (low) | precision/recall of the person share on RailGoerl24 person vs non-person boxes |
| 48 | bottom-edge exclusion (perception.py:162) | v < H − 2 | blobs touching the bottom cannot be camera-only | **L** | v12, from a ride near-miss (#31) | geometric reason (no foot row) | **FLAG-L** (low; the geometric reason is sound) | – (state it as geometry; check on RailGoerl24 near scenes) |
| 49 | row limit (perception.py:168) | 10 rows | assignment rule | rule | ASSIGNMENT.md | – | ok | – |
| 50 | BACKGROUND class set (camera.py:32-33) | 31 Vistas ids, **including Rail Track (12) and Bridge (16)** | anything labelled with these is invisible to the blob cues | H | hand list | **contradicted** outside: RailGoerl24 bicycle between the rails is 91 % "Rail Track" (railgoerl24_summary.md); synthetic block and tripod "Rail Track" at every range (ROBUSTNESS finding 1) | **FLAG-H** (high) | per-class confusion of on-track objects on RailGoerl24 objects scenes and OSDaR23 cuboids; replace the closed list by an anomaly score (RbA) with a threshold set on RailSem19 / OSDaR23 clear track |
| 51 | rail probability threshold (camera.py:109) | 128/255 | rail mask | P | = 0.5 posterior | standard | ok | – |
| 52 | segmenter input (camera.py:55) | 704 × 1280, fp16 on GPU | model input | H | runtime | model card | ok | – |
| 53 | track follower (camera.py:127-155) | stop after 25 missed rows (only above row H−200); tolerance max(4 px, 0.5·width) + 2·misses; start score \|c − u_vp\| + 2\|w − w_exp\|; reject w < 0.3·w_exp; corridor ±2.5 band widths | follows the ego band | H | works on the ride | **contradicted** outside: OSDaR23 multi-track and turnout clips 0-2/10 frames within 0.75 m (osdar23_summary.md) | **FLAG-H** | band-centre error vs ground truth on RailSem19 (rail polylines) and OSDaR23 track polylines as a function of these constants |
| 54 | sky cut (camera.py:224) | rows above V_H − 40 ignored | no blobs in the sky | H | – | geometry: an object no taller than the camera (2.27 m) has its top below the horizon at any range; taller objects (vehicles) keep their lower part | ok (low) | – |
| 55 | min blob height (camera.py:232) | 3 px | ignore tiny blobs | H | – | – | ok (low) | – |
| 56 | structure width (camera.py:237) | blobs wider than **6 m** dropped | treated as bridges / structures | H | "wider than 6 m = structure" | none; a road vehicle or trailer across a level crossing is wider than 6 m and would be dropped | **FLAG-H** (high) | widths of hazard objects at crossings (OSDaR23 road_vehicle cuboids; level-crossing accident reports) vs widths of overhead structures; an above/on-track test (the bottom row on the ground plane) instead of width |
| 57 | foot-row tolerance (camera.py:258) | 2·3.7 + 2.0 + F·max(**5 m, 3 %**)·/Z² | which blobs can belong to a range | H | the 5 m / 3 % term is the **scorer's matching gate** (CLAUDE.md), not a sensor property | none | **FLAG-H** | radar range sd (0.26-0.40 m, measured) + odometer error, giving a physically derived gate |
| 58 | size ratio (camera.py:269) | 0.25-2.0 × a 1.7 m person | blob height plausibility | P (Dollar) | the paper gives detector limits, not this ratio | RailGoerl24: lying persons need ≥ 25 % of standing height (DECISIONS #45) | **FLAG-H** (low) | the height distribution of hazard objects (OSDaR23 cuboid heights; RailGoerl24 objects) |
| 59 | occluded() geometry (camera.py:284) | occluder bottom > v0 + tol, top < v0 − 0.3·hp, \|du\| < w/2 + 0.5 m | "view blocked" → camera gives no evidence | H | **never measured**: no eval script reads the `occluded` cue | none | **FLAG-H** | firing rate and correctness on the occlusion tests proposed in q_eval_honesty.md (real occluder pastes; OSDaR23 occluded persons) |
| 60 | rail-gap window (camera.py:300-302) | 0.8·hp above the foot; only rows nearer than F/450 (450 m) | "hole behind the body" cue | H/F | 450 m ≈ mask reach 415 m (tools/rails) | none | **FLAG-H** (low) | gap distributions for real persons vs clear track on RailGoerl24 (persons on the track) |
| 61 | hole condition (camera.py:306) | band top < window − 2 rows | gap counts only as a hole | H | #21 | – | ok (low) | – |
| 62 | width window (camera.py:309) | ±max(2, 0.1·(v0 − v_h)) rows | extra-rail-width cue | H | – | none | **FLAG-H** (low) | turnout width profiles on RailSem19 / OSDaR23 switch annotations |
| 63 | person cue share (camera.py:297) | person_frac ≥ 0.5 | blob counts as a person | H | – | none | **FLAG-H** (low) | as #47 |
| 64 | centre extrapolation (camera.py:208-210) | 40 farthest rows; < 10 rows → u_vp | track centre beyond the band | H | – | – | ok (low) | – |
| 65 | reach fallback (camera.py:124, 192) | 5000 m if dv ≤ 0.5 px | – | I | – | – | inert | – |
| 66 | TIERS (confidence.py:28; cue_llr.json) | 0/10/13/16/20/25/30/45 px | pixel-size bins of the cue table | P + **L** | finer tiers after dev_v6 showed one 264-495 m tier was too coarse (DECISIONS:50) | none | **FLAG-L** | tiers with equal counts of real persons (or with equal recall steps) on RailGoerl24, fixed before fitting |
| 67 | gap bins (confidence.py:55) | 0.3 / 0.7 | lo / mid / hi hole | H | – | none | **FLAG-H** (low) | quantiles of the gap cue for real persons (RailGoerl24) |
| 68 | width bins (confidence.py:57) | 1.4 / 2.0 | normal / wide / very wide | H | – | none | **FLAG-H** (low) | width ratio at real turnouts (OSDaR23 switch annotations) vs plain track |
| 69 | LLR_FRAME_CAP (confidence.py:30) | 2.0 | per-frame llr clip | I | max \|κ·Σ\| = 0.15 × (3 + 1.06) ≈ 0.6 never reaches it | – | inert | – |
| 70 | κ, correlated-frame discount (cue_llr.json; clip in fit_cue_llr.py:213) | **0.15** | multiplies every per-frame camera llr | H | the data value is (1 − ρ)/(1 + ρ) = **0.013** (ρ 0.975, n 26558); 0.15 is the lower clip, so the camera gets ~12× more evidence per frame than the fit says; κ at 0.025, twice the data value (the run in sens.md; the data value itself was not run): alarm FA 27 → 3 frames, far person label 427 → 404 m. **External refit (2026-12-10, PR for #70/#160, `eval/out/cue_refit_fit.md`): κ = 0.088** from the residual 200 ms lag correlation on external sequences, ρ_H0 0.62 (OSDaR23 places, n 2158), ρ_H1 0.84 (RailGoerl24 persons at 0.5 s, n 2911, AR(1) to 200 ms; the lag-1 s check shows slower than AR(1) decay, so this is the conservative side); the residual removes the deterministic tier-to-tier step of an approaching place, which inflates a raw correlation (raw ρ on these data 0.69-0.71; the old fit's 0.975 was raw, on ride H0 only). Not adopted: the candidate with it failed the pre-registered ride / suite criteria (`eval/out/cue_refit_results.md`) | external refit only (not in solution/) | **FLAG-H** (high) in the submission; external value available | adopt only together with a cue table whose H0 matches busy scenery (#71) |
| 71 | cue-table llr values (cue_llr.json joint, width) | e.g. tier 6 'thing\|na' +3.0, 'none\|na' −0.94 | per-frame camera evidence | F + S + **L** | H0 = ride frames 0-449; H1 = near-person pastes; per-tier "blob seen" rate **recalibrated to the two real persons** (#18) because pastes were seen more often (tier 3: 0.38 vs real 0.06; tier 4: 0.70 vs 0.33). **External refit (2026-12-10, `eval/fit_cue_llr_external.py`, pre-registered `eval/out/cue_refit_prereg.md`):** H1 = 6,029 RailGoerl24 on-band persons (native + 2×2/3×3/4×4 scale mosaics), H0 = 81,098 clear ranges (RailGoerl24 + OSDaR23). Real-person blob rate per tier 0.01 / 0.02 / 0.05 / 0.11 / 0.33 / 0.35 / 0.51 / 0.88 (tier 4: 0.33, the same as the ride's two persons); H0 blob rate only 0.2-2 %. Held-out on the ride: both persons alarmed ~300 m earlier, but turnout 2 alarmed (61 frames, 57 person rows) and the suite's false-alarm time rose 329 → 920 s (scenario A ~68 s in every condition): **FAIL**. Cause: external clear track (a test site, S-Bahn) is much cleaner than this ride (0.2-2 % vs 10-26 % blob rate in #70), so a blob gets +4. The gap and width cells also do not transfer (RailGoerl24 band geometry) | leave-one-person-out only (lopo.md); external refit failed held-out | **FLAG-L** (high) | H0 from cluttered external scenery (RailSem19, more OSDaR23 stations); keep the external H1 rates |
| 72 | shrinkage and clip (fit_cue_llr.py:40, 164) | 20 pseudo-counts; clip ±3 | regularises the table | H | tiers 5-7 sit at the +3 clip, so the clip **is** the value. **External refit: grouped 5-fold CV log-loss over a pre-registered grid chose 100 pseudo-counts, clip ±4** (CV loss 0.556; v16's 20 / ±3 gives 0.560); the clip still binds at tiers 6-7, because H0 almost never shows a person blob there | external CV (refit not adopted) | **FLAG-H** in the submission | the same CV once H0 is representative (#71) |
| 73 | MIN_COUNT (fit_cue_llr.py:39) | 3 raw observations | thin cells give 0 | **S** | made for scenario false alarms of synth_v10 (#30). **External refit: the same CV chose 10** (3 is within 0.001 of the best loss; the tie rule prefers the larger) | external CV (refit not adopted) | **FLAG-S** in the submission | – |
| 74 | person evidence (confidence.py:99-100, 110) | step ±1 per frame; clamp [−4, 6]; class 'person' at > 2.0 | person vs obstacle | H | – | none; v17d gives 33 wrong person rows, rain 128 tripod rows called person | **FLAG-H** | Wald SPRT thresholds from per-frame person-cue rates: P(person label \| person) from RailGoerl24 (0.84-0.97 at ≥ 30 px on the corridor), P(person label \| non-person) from OSDaR23 / synthetic objects; A = (1 − β)/α for a stated α, β |
| 75 | ZERO_TABLE κ (confidence.py:29) | 0.5 | fallback if no table | I | table is shipped | – | inert | – |
| 76 | camera-only MIN_H_PX (confidence.py:119) | 20 px | camera-only needs a ≥ 20 px person | H | "strict by design" (#17) | external: recall 0.58-0.77 at 14-60 px (RailGoerl24) | **FLAG-H** (low) | false person blobs per frame by height on RailGoerl24 (0.32 unmatched person blobs / frame overall) |
| 77 | camera-only MAX_LAT_M (confidence.py:120) | 1.5 m (CORRIDOR_HALF_M is 1.6 m) | lateral gate | H | inconsistent with #31 | none | **FLAG-H** (low) | use #31 |
| 78 | camera-only BIN_M (confidence.py:121) | 6 m | same candidate if within | H | – | none | **FLAG-H** (low) | foot-row range sd vs range (RailGoerl24 static scenes: 40 m → 30-33 m, 80 m → 47-57 m shows the bin is too small far out) |
| 79 | camera-only NEED_HITS (confidence.py:122, 156-159) | 10 of the last 12 frames; dropped if none of the last 6 | camera-only confirmation | H (user) | camera_fp.md: 0 rows from 110 events | none | **FLAG-H** | binomial false-confirmation rate from the per-frame false person rate on clear track (RailGoerl24: 0.32 / frame unmatched, OSDaR23) and the true-hit rate on persons → chosen M-of-N for a stated false-alarm target |
| 80 | camera-only radar gate (confidence.py:137) | max(10 m, 5 %·Z, 2σZ²/F) | blob explained by a radar object | H/P | the last term is the foot-row range uncertainty | partly physics | **FLAG-H** (low) | measured foot-row range error (RailGoerl24 static scenes) |
| 81 | camera-only confidence (confidence.py:163) | **0.6 fixed** | confidence of every camera-only row | H | – | none; not a probability estimate | **FLAG-H** | the precision of camera-only rows on held-out data (synthetic scene J, RailGoerl24 crossing scenes) |
| 82 | radar history (tracking.py:88, 93) | median and sd of the last 15 measurements | s_obj, stillness | H | – | – | ok (low) | – |
| 83 | pitch window (tracking.py:61) | 1000 ms causal mean | INS pitch for the horizon | H/F | the pitch model was fitted with it | – | ok | – |
| 84 | map: max offset (osm_map.py:37) | 15 m | off the mapped track → no map prior | H | – | none; the parallel track is **5.8 m** away (#35), inside the gate, so a train on the other track would get this track's structures | **FLAG-H** | GNSS lateral error distribution (fix-quality based) and local track spacing (OSM parallel ways): gate below half the track spacing |
| 85 | map: hysteresis and look-behind (osm_map.py:42, 52) | 5 m, −5 m | direction of travel; features just behind | H | – | – | ok (low) | – |
| 86 | metres per degree (osm_map.py:15, 24) | 111320·cos(lat), 110574 | local projection | P | WGS84 approximation | physics | ok | – |
| 87 | osm_infra.json (artefact) | 1 track way, mapped bridges | map prior | X | OpenStreetMap; INS path median 1.8 m from it | external data; OSM has no switches here | ok | – |
| 88 | segmentation model (camera.py:37) | Mask2Former Swin-L, Mapillary Vistas | all camera cues | X | pretrained | external | ok | – |

Unused code that carries numbers but never runs: `FrameView._horizon()` (camera.py:157-176: 30-150 m, 40 rows, 2.5·MAD,
±15 px), `FrameView.person_blobs()` (h < 6), `IMG_W`, `IMG_H`, `ROLL_DEG`. Not counted.

## 3. Evaluation-side constants that shape the held-out numbers (not counted above)

| name (file:line) | value | effect |
|---|---|---|
| PITCH_FIX_PX (inject_synth.py:39) | 5.5 px | paste foot row shift (DECISIONS #12) |
| K_PITCH (inject_synth.py:40) | 81.2 px/deg | body pitch in pastes (#23) |
| person paste height (inject_synth.py:114) | 1.75 m | pastes are 3 % taller than the solution's 1.7 m person |
| paste blur (inject_synth.py:79) | Gaussian σ 0.6 px at every range | pastes are as sharp at 800 m as at 40 m |
| JPEG_Q (inject_synth.py:37) | 90 | one re-encode |
| ON_TRACK_M (inject_synth2.py:32) | 1.0 m | hazard vs beside label in the scenes |
| own_eval sustained rule | 4 of 5 frames | first-sustained ranges (off by up to one frame, #51) |

## 4. Counts

| | count |
|---|---|
| numbers / number groups listed in sections 1-2 | 88 |
| inert or unused | 6 (#6, #24, #36, #65, #69, #75) |
| active and **flagged** | **49** |
| of which tuned on the ride with labels in view (FLAG-L) | 12 (#13, #22, #23, #26, #27, #28, #33, #34, #45, #48, #66, #71; #28 is partly S too) |
| of which tuned on synthetic data (FLAG-S) | 1 (#73) |
| of which hand-set without outside support (FLAG-H) | 36 (16 of them marked "low" impact) |
| active and not flagged (fitted installation properties, physics, standards, or externally checked) | 33 |

The flagged set includes several numbers that barely matter (marked "low"). The ones marked "high" decide the
headline numbers.

## 5. The five most worrying constants

1. **The radar-only cap, the prior and the alarm level together (#15, #17, #27): −2.0, 1.0, 0.3.** Radar alone reaches
   0.27, 0.03 below the alarm level, which was itself fixed after development results had been seen. None of the
   three numbers comes from a statistic; ×0.8 on the prior triples alarm false-alarm frames (27 → 81). Needs: a
   base rate and a radar-only AUC from labelled external radar data, and a pre-registered operating point.
2. **κ = 0.15 (#70).** It is the lower clip of the fit, not the fitted 0.013, so every camera frame counts ~12× more
   than the data say. At κ 0.025 (twice the data value; the data value itself was not run) the far person is labelled 22 m later but alarm false alarms fall from
   27 to 3 frames. Needs: the H1 autocorrelation on real persons, or a calibration of the summed evidence. *Update 2026-12-10: an external refit gives κ = 0.088 (#70 row); not adopted, see item 3.*
3. **The cue table recalibrated on the two labelled persons (#71, with #66 and #72).** The main camera likelihood is
   in-sample: the paste model was never fixed (audit M11/M13), and the per-tier detection rate was set to the two
   real persons instead. Tiers 5-7 sit at the ±3 clip. Needs: a refit on RailGoerl24 persons and OSDaR23 /
   RailSem19 clear track, with this ride as the held-out test. *Update 2026-12-10: done (`eval/out/cue_refit_results.md`): real-person rates transfer, but external clear
   track is far cleaner than this ride, so the refit raises false alarms on the ride and the scenes (pre-registered FAIL).
   Next: a cluttered external H0.*
4. **The map gate and penalty (#22, #23): 8 m / 3 %, −1.0 log-odds, no floor.** They produce the "0 s under alarm"
   headline. They were set with T2's identity known, on the single mapped structure ahead. A person standing within
   8 m of a mapped bridge or crossing is pushed down and loses the floor, and that case is untested. #84 adds a
   15 m track-match gate that is wider than the 5.8 m track spacing.
5. **The closed BACKGROUND list including "Rail Track", and the 6 m structure-width filter (#50, #56).** Anything
   the segmenter calls Rail Track is invisible: blocks, tripods, and a bicycle on RailGoerl24 that is 91 % Rail Track.
   Anything wider than 6 m is treated as a bridge, so a lorry across a level crossing would be dropped. Both are
   hand-set, and external data contradict the first.

Runners-up: STALE_DROP_S 60 s (#13, L), the row tolerance that borrows the scorer's 5 m / 3 % gate (#57), the fixed
0.6 camera-only confidence (#81), the never-measured occlusion geometry (#59), and CONFIRM_N with a mismatched
citation (#10).

## 6. v22 candidate constants (blob study, `solution_v22/`; not adopted, pre-registration `eval/out/blob_study_prereg.md`)

None of these is in the submission. All were set a priori and not tuned on any run; the rows say what each rests on.

| # | name (file) | value | what it does | set | evidence today | outside the ride? | flag | evidence that would justify it |
|---|---|---|---|---|---|---|---|---|
| 89 | N_POS, HP_LO, HP_HI (railprofile.py) | 24 positions, 8-160 px, log-spaced | fixed-length rail profile; pixel size, not range, so cameras compare | H | a spacing of 0.13 in ln hp (13 % of range) so that the windows of neighbours overlap | none | **FLAG-H** (low) | the gate decision at 12 and 48 positions on the same data |
| 90 | J_NEAR, J_FAR, J_MIN (railprofile.py) | neighbours 5 <= \|j - k\| <= 12, at least 4 | clutter of the neighbourhood, own object excluded | H | the foot-row window spans up to +-40 % of range at far ranges = +-3-4 positions (derived from `row_tol`) | physics of the window | **FLAG-H** (mid) | the same, plus a simulated object placed in neighbouring windows |
| 91 | PSEUDO (railprofile.py) | 4 pseudo-positions toward the external clear-track rate | shrinks the clutter rate of a frame | H | – | external prior | **FLAG-H** (low) | sensitivity of T1-T3 |
| 92 | TAU_S (railprofile.py) | 3 s | time constant of the moving mean and variance of the noise level | H | 15 ride frames, ~50 m of travel; weight 1 - exp(-dt / tau), so frame-rate independent | none | **FLAG-H** (mid) | the noise level's autocorrelation time on OSDaR23 / RailSem19 sequences |
| 93 | L_MIN (railprofile.py) | 1.0 nat | a blob is called when ln(p1 / pi^) >= 1 | H | the cue table gives +2 to +3 for a blob; +1 is where one frame cannot decide | none | **FLAG-H** (mid) | post-hoc ride runs: 0.5 gives 0 false-alarm frames (AUC 0.894), 1.5 gives 42 frames (AUC 0.65): the value 1.0 sits near an edge; the suite was not run for them |
| 94 | blob_gate.json p1 and pi0 per tier (made by eval/make_blob_gate.py) | p1_thing 0.01 / 0.02 / 0.05 / 0.11 / 0.33 / 0.35 / 0.51 / 0.88; pi0_thing 0.2-2 % | share of external persons / clear queries with a blob | X | 6,029 RailGoerl24 persons, 81,098 clear queries (cue_refit_samples_v21b), no ride data | external | ok (the person side transfers, #71) | RailSem19 / more OSDaR23 clear track for pi0 |
| 95 | FAIL_ROWS, FILL_MAX_FRAMES (railprofile.py) | 40 valid band rows; reuse of the last good band for 10 frames (2 s) | a mask exists for every frame; filled frames give no camera evidence | H | ride: 0 failed frames (fewest valid rows 139); unit test with 10 % of segmentations dropped | none | **FLAG-H** (low) | stress packages with real segmentation failures |
| 96 | gate for case 4 (confidence.py, `GATE_MODE`) | neutral: no blob evidence at all when the local noise is too high | pre-registered v22 behaviour | H | **contradicted on the ride**: turnout 1 reaches 0.30 for 4 frames (R1 FAIL) because the "no blob" evidence (-2.05 at tier 7) is dropped; keeping it (`keepnone`) reproduces v16 on the ride | – | **FLAG-H** (high) | a Bayesian version, ln((1 - p1) / (1 - pi^)) for "none" |
| 97 | STAB_K, STAB_WINDOW_MS (aug24.py) | 5 previous frames within 2 s | shape stability: how many past frames a blob is compared with | H | a priori: 1 s of travel at ride speed; v24 prereg S1 | none | **FLAG-H** (mid) | N sweep with a sequence data set |
| 98 | STAB_LN_H, STAB_LAT0, STAB_LAT_PER_M, STAB_IOU | 0.3; 0.6 m + 0.25 m per 100 m; 0.25 | a past blob is consistent if height within e^0.3, lateral error within the tolerance, aligned-mask IoU >= 0.25 | H | a priori: person 0.5 m wide, one pixel of mask edge is 1.1 m at 1000 m | none | **FLAG-H** (high: tripod A=0.69 vs persons 0.18 on the ride; thin real objects flicker) | tolerance in pixels, not metres, at far range |
| 99 | STAB_W_MAX_CUT | 0.5: blob/gap evidence x (1 - 0.5 A) | an artifact score of 1 halves the evidence, never flips it | H | a priori | none | **FLAG-H** (mid) | learned weight from external sequences |
| 100 | STACK_N, STACK_WINDOW_MS, STACK_BOX_W/H, STACK_MIN_FRAMES | 5; 1.5 s; 0.8 hp x 1.1 hp; 3 | motion-compensated stacking of label masks | H | a priori; N in {3, 9} reported | none | **FLAG-H** (mid) | sub-pixel registration |
| 101 | solution_v24/stack_theta.json | thing 0.4, person 0.2 | stacked fill needed for a stack-assisted blob | X | ride label-free clear-track queries (eval/v24_theta_probe.py, seed 24, hazards +-30 m skipped): smallest grid value with stacked false rate <= single-frame rate at hp < 16 px. NOT set on labelled persons | ride (label-free) | **contradicted** (181 false-alarm frames: a static structure fills the box in every frame; see v24_results.md) | fill threshold per place, with the noise statistic |
| 102 | APP_MIN_HP, APP_CLIP, APP_W_FRAME, APP_W_CLASS | 24 px; +-1 nat; 0.25; 0.5 | silhouette evidence only for resolved blobs, clipped, small weight | H | a priori (support cue, not a source) | none | ok (effect <= 0.25 nat) | |
| 103 | solution_v24/appearance_llr.json (eval/make_appearance.py) | Gaussians of ln(w/h), fill, ln(height m): person n=2937, non-person n=40 | silhouette person vs non-person | X | RailGoerl24 clean scenarios, native frames; external only | external | **FLAG-X** (the non-person class has 40 samples; on the ride every blob scores about +1: no discrimination) | RailSem19 / OSDaR23 poles |
| 104 | GOOD_VALID, GOOD_CONF, GOOD_W, GOOD_FAILS, TAU_S (goodseg.py) | 0.9; 0.5; [0.8, 1.25]; 2 positions; 3 s | good rail segment from moving statistics of the band | H | a priori. Result on the ride: good reach median 182 m although the band reaches 428 m: the width criterion fails far out | none | **contradicted** (too strict; 0.5 weight beyond it removed tripod coverage) | width tolerance growing with range |
| 105 | GOOD_MARGIN, GOOD_W_BEYOND, NOISE_K, NOISE_FLOOR, W_FLOOR | 1.2; 0.5; 5; 0.5; 0.35 | weights of evidence beyond the good segment, noise down-weight, overall floor | H | a priori | none | **FLAG-H** (mid) | |
| 106 | align sigma_b, luminance gain/offset (eval/v24_align_apply.py) | 0.4 px Gaussian blur; per frame gain/offset to the ride's lower-half mean 86.9, sd 36.1 | external frames made statistically comparable to the ride | X | label-free image statistics, 120 random frames each (Laplacian variance 1433 vs 1971, noise 1.48 vs 2.97) | ride + external stats | see v24_align_eval.md | |
| 107 | ROW_MAX, MIN_PTS, FB_MAX_PX, RANSAC thr (solution_v25/align25.py) | 80 rows; 25 points; 0.5 px; 0.6 px | image registration of consecutive frames (corners above the near ground, forward-backward check, inlier limit) | H | a priori; checked on label-free ride background (held-out corners: 0.17 px median chained over 8 frames) | ride (label-free) | ok | other cameras |
| 108 | Z_MIN, Z_MAX, MAX_TRACKS (crop25.py) | 200 m, 700 m; 4 | where the x4 crop pass runs | H | range bands of the v24 far study, which was seen on the ride's persons; the ride never has more than 4 such tracks | ride (seen) | **FLAG-H** (a busy line can crowd out a farther person) | suite with more tracks |
| 109 | person box 0.35 hp x 0.9 hp; gate = row_tol(Z) x 1.6 m | - | score of a crop = largest box mean of the person probability in the gate | H | a priori (v25 A1) | none | **FLAG-H** (mid): at 400-700 m the gates of neighbouring tracks overlap completely | - |
| 110 | solution_v25/far25.json | threshold 0.0021 (3 crops), 0.0029 (1 crop); term 2.0 / 2.0 / 2.0 / 1.94 / 1.43 nat per range bin; 3 frames | crop evidence in the log-odds | X | FAR set, DEV half (eval/v25_make_table.py): threshold = 5 % of clear windows, term = ln(Wilson low TPR / Wilson high FPR) | external + pasted + ride background (label-free) | **contradicted** (fires on 15 % of CHECK clear windows, not 5 %; see v25_results.md) | threshold from many more independent clear places |
