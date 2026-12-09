# Production conditions: what the evaluations cover, and where the system is weak or untested

Independent production-readiness analysis, 2026-12-08. Scope, as written on 2026-12-08: the then-submitted solution (v15, `solution/`) and the
offline candidates v16 (drift tracker) and v17d (speed). Since 2026-12-09 v16 is the submitted code (DECISIONS #54; same ride output as v15). `evaluate.py` and its output were not opened or used.

## 1. Method

1. Built an operational design domain (ODD) for a forward obstacle-detection system on a locomotive (objects, range,
   track geometry, lighting, weather, image quality, sensors and calibration, platform, operations).
2. For each condition, looked for evidence in `eval/ROBUSTNESS.md`, `eval/out/suite_table.md`,
   `eval/out/suite_by_condition.md`, `eval/out/osdar23_summary.md`, `eval/out/railgoerl24_summary.md`,
   `eval/out/railgoerl24_e2e.md`, `eval/out/railgoerl24_vp_check.md`, `eval/out/sens.md`, `eval/out/camera_fp.md`,
   `eval/out/causality.md`, `DECISIONS.md` (#1-46), `REPORT.md` s3-4, `reviews/eval_audit.md`, and in the generators
   `eval/stress.py`, `eval/synth_objects.py`, `eval/inject_synth.py`, `eval/inject_synth2.py`.
3. Read the run-time code where the evidence was silent (`solution/perception.py`, `tracking.py`, `camera.py`,
   `params.py`) to find structural limits (what the code cannot do whatever the data).
4. One new check, made for this document (no solution file changed): the solution's own `RadarTracks` fed with the
   ride's INS and a synthetic, noise-free radar track that moves along the track at a constant speed (script kept in
   the session scratchpad, not in the repo). Result in section 2, row "moving objects".

Evidence quality labels: **R** = the real ride (one ride, in-sample: 12+ versions chosen on it); **X** = external real
data (OSDaR23, RailGoerl24; camera stage only, no radar); **S** = synthetic paste or image transform on the ride's
frames, re-segmented; **C** = code inspection or an offline unit check; **none** = no evidence.
Risk = likelihood in a deployment x severity for a person or obstacle on the track (H/M/L each; listed as e.g. H x H).

**What the real evidence base is.** One ride, 165 s, 1.13 km, heading 186.0-186.4 deg (dead straight), speed 0-8.5 m/s
(<= 31 km/h), climbing 9 m (pitch 0.2-0.8 deg), daylight, a single track under construction, GNSS fix
`PQ_FloatSolution` throughout, 778 frames with 164-234 ms spacing (no drops), 205 radar reports every ~0.8 s, five
radar tracks, all still. Hazards: two standing adults on the track and one surveying tripod; non-hazards: two
turnouts and a road bridge. Everything else is synthetic or external. All synthetic persons are cut-outs of **one**
person (the far person, frames 720/750), standing, seen from behind/front at one place (`eval/synth_objects.py`,
`eval/inject_synth.py`); all synthetic radar tracks are transplants of the same **five** real tracks T0-T4
(`eval/inject_synth2.py`), and the synthetic backgrounds are frames 0-449, also the H0 background of the cue fit
(`DECISIONS.md` #27).

Notation: "person m" = first sustained range classed person at confidence >= 0.3; "cov" = share of 0-400 m frames
alarmed (>= 0.3); "FA s" = seconds with an alarm (>= 0.3) on a non-hazard or on nothing. Numbers are v15 unless
marked.

## 2. Coverage matrix

| condition | covered by | result | evidence quality | risk |
|---|---|---|---|---|
| **Objects** | | | | |
| Standing adult on the track, still | R: ride persons; S: scenes A, B, E, F, G; X: RailGoerl24 e2e | Ride: person 437 / 427 m, first row 802 / 946 m (radar), cov 0-400 1.0, range error median -0.4 / -0.8 m (`REPORT.md` s3). Synthetic P1 308 m (`REPORT.md` s3); scene F persons 349 / 194 m (`suite_table.md`). RailGoerl24 clean single-track: seen on corridor 0.32 / 0.84 / 0.97 / 0.99 for 14-30 / 30-60 / 60-120 / >= 120 px | R in-sample (2 people); S one cut-out; X good but single-track only | M x H (core case works; synthetic reach ~200-350 m, well below the ride's 430 m) |
| Person walking / running **along** the track (towards or away) | C: new check (this document) | `RadarTracks` confirms an object only if sd(range + odometer) <= 1.5 m (`params.py` STILL_SD_MAX_M). Track moving at 0.5 / 1.0 / 1.4 / 3.0 m/s, or -1.4 / -10 m/s: confirmed in 9 / 3 / 1 / 0 % and 2 / 0 % of reports (still: 98 %). Unconfirmed tracks produce **no row** (`perception.py`). [Planning-time estimate; measured radar-only (no moving image paste) in section 5: rows only for the first seconds after a moving object appears.] Only the camera-only path is left (persons, >= 20 px, 10 of 12 frames, `DECISIONS.md` #17; synthetic P3 first at 199 m, 0-200 m coverage 43/119) | C (noise-free; real noise makes it worse) | **H x H** |
| Person **crossing** the track (lateral motion) | X: RailGoerl24 "crossing"; S: none | Segmenter recall 0.83; on-corridor as person 0.58 (clean scenarios, `railgoerl24_e2e.md`). Along-track range constant, so radar would confirm if it tracks it for 3 reports (2.4 s); not tested with radar | X camera only | H x H |
| Lying person | X: RailGoerl24 | Segmenter recall 0.61 (`railgoerl24_summary.md`); far lying persons not segmented at all; e2e 0.01 but only in geometry-excluded scenes (audit E6: reasoning, not a measurement). Person cue needs a blob >= 25 % of standing 1.7 m height (`camera.py` ratio 0.25-2.0) | X segmenter only; e2e not valid | **H x H** (fallen or intoxicated people are a classic rail casualty) |
| Crouching / sitting person | X: RailGoerl24 | Recall 0.84; on corridor as person 0.51 (clean) | X | M x H |
| Children | X: RailGoerl24 | Recall 0.75 (median 37 px); on corridor 0.32 on all scenarios (all child scenes are geometry-excluded) | X, excluded geometry | M x H |
| Groups | X: RailGoerl24; S: scene G | Recall 0.79; on corridor 0.92 clean / 0.45 all; scene G: clusters reported once at the radar range, 3 of 7 labels alarmed, a block 10 m in front of two persons missed (`ROBUSTNESS.md` s2) | X + S | M x M |
| Partially visible person (cropped paste; real occlusion untested, issue #104) | S: scene A P2 (lower 60 % cropped from the paste, no occluder; radar stale < 350 m) | P2 never classed person; first alarm 466-468 m, then v13+ keeps it as a 0.16 caution (`REPORT.md` s3; `suite_table.md:244` first alarm 467.9 m, P2 cov 0.07; audit BB2) | S single example; v13 built for it | M x H |
| Hi-vis, costumes, backlit persons | X: RailGoerl24 | Recall 0.96 / 0.93 / 0.91; on corridor 0.90 / 0.86 / 0.95 (clean) | X | L x M |
| Person 1.6-2.5 m beside the track (gauge edge) | X: RailGoerl24 (audit E2) | Put on the corridor 36 % (all) / 3.6 % (isolated) (`ROBUSTNESS.md` s4) | X | M x M (false alarm; also ambiguous whether it is a hazard) |
| Bystander 2.5-8 m beside the track | X: RailGoerl24; S: scene D (3 m, own radar track) | Isolated: 0.9 % (9/965) on corridor; with someone near the track inside the range window: 65 % (596/918). Scene D bystander stays 0.16-0.25 | X + S single | M x M (false alarms in stations) |
| Road vehicle on a level crossing (car, truck, bus) | none | Not tested. Code: blobs wider than 6 m are dropped as "structure" and blobs taller than 2 x 1.7 m are not candidates (`camera.py` lines 237, 269): a truck broadside fails both, so radar-only 0.27 at best, then "no blob" evidence pushes it to the 0.16 floor | C only | **H x H** |
| Rail vehicle on the track (train, trolley, maintenance vehicle) | X: OSDaR23 construction vehicle (band only) | Not tested as a hazard. Moving train: radar never confirms it (row "walking"). Still wagon: same size filters as a truck | C | M x H |
| Large animal (cow, deer, horse, boar) | none | Mapillary "Ground Animal" (class 1) is a non-background blob, so it can be a "thing" cue but never a person; camera-only path is persons only; animals usually move (row "walking") | C | M x H (region-dependent) |
| Small animal | X: OSDaR23 squirrel | Squirrel at 31-36 m never segmented (`osdar23_summary.md`) | X single | M x L |
| Low / flat object on the rails (block, rock, box, toolbox, bicycle lying) | S: scenes C, E, F; X: RailGoerl24 bicycles | 0.6 m block never alarmed (scene C), 0.3 m block only via a neighbour's blob (scene E), scene F block cov 0.25; segmenter labels them "Rail Track". Bicycle lying between rails non-background 11 % of 65 boxes (91 % of box = Rail Track); standing bicycle 77 % of 82 | S (drawn objects) + X real | **H x H** |
| Mid-size unknown object (drum, barrier, trolley) | S: scenes D, E | Drum alarmed from 486 m but "Rail Track" from ~140 m, demoted 0.98 -> 0.16 at 100 m; barrier only from 90 m (radar from 109 m) (`ROBUSTNESS.md` s3.1, s3.6) | S drawn / one real cut-out | H x H |
| Thin vertical object (pole, tripod, signal mast) | R: tripod; S: scene C tripod | Ride tripod: first alarm 1100 m, cov 0-100 0/39, 200-400 41/132 (`REPORT.md` s3); scene C tripod never alarmed | R single + S | M x H |
| Thin long object across or along the track (fallen tree, branch, beam, rail, cable, pipe) | none | Not tested. Long objects across the track are low and wide (> 6 m rule may drop them), along the track they look like rails; radar RCS unknown | none | **H x H** |
| Overhead hazards (fallen catenary, low branch) | none | Not in scope: cues are read at a foot row on the ground, so a hanging object has no foot row to match (code reading) | none | M x H |
| Debris / ballast washout, track damage | none | Out of scope (no track-integrity cue) | none | L x H |
| Several objects close together | S: scenes E, G | One report per cluster at the radar range; nearest invisible member (block 10 m before two people) gives a report 10 m too far (`ROBUSTNESS.md` s3.5) | S | M x M |
| Occlusion by a nearer object | R: far person shadowed by near person (T1 stale < 361 m); scene A P2 is not evidence here (cropped paste, no occluder; occluder test R5 not run, audit BB3) | Ride: far person kept through staleness (cov 1.0) | R single | M x H |
| **Range** | | | | |
| 0-28 m (camera dead zone; bottom row ~29 m with F = 10572 px m) | R: radar on persons | Ride persons 0-100 m covered 109/109 and 91/91 by radar + memory. Tripod 0-100 m 0/39 at >= 0.3. Camera-only cannot start from a blob touching the image bottom (v12). Object entering the track inside 28 m: untested | R (still objects only) | M x H |
| 28-100 m | R, S, X | People fully covered; barrier only from 90 m; drum demoted to caution at 100 m | R + S | M x H |
| 100-400 m | R, S | Ride cov 0.83 (0.3 all hazards); scenes F/G/A clean cov 0.40 (`suite_by_condition.md`) | R in-sample, S held-out-ish | M x H |
| 400-700 m | R | People 27/179 and 17/179 at >= 0.3 (cautions at >= 0: 100 %); radar-only confidence caps at 0.27 | R | M x M |
| 700 m + | R | Radar first rows 802 / 946 / 1166 m; alarm only via weak camera cues ("margin effect", `ROBUSTNESS.md` s3.4) | R | L x M |
| **Track geometry** | | | | |
| Straight, single track | R, X | Works (above) | R + X | - |
| Curves | X: OSDaR23 (sharp curve R ~ 190 m, underground approach, under bridge) | Ego track leaves the 17 deg view beyond ~30-50 m; Z ~ 0.3 R (57 m at R 190 m, 90 m at R 300 m) (`ROBUSTNESS.md` finding 9). Ride heading range 0.4 deg: no curve at all in the real data; radar behaviour on curves (its gating) unknown | X 2 clips | **H x H** |
| Grades / vertical curves | R (0.8 % grade); C: pitch model #19 | INS-pitch horizon checked in-sample (on the people's foot rows that prompted it): row residual 3.29 -> 2.44 px; without it 163 FA frames, AUC 0.70 (`sens.md`). Crests and sags (grade change ahead) untested | R single grade | M x M |
| Turnouts / switches | R: T2, T4; X: OSDaR23 calibration / switch clips; RailGoerl24 Weichenstellung | Ride turnout 1 stays at the 0.16 floor and turnout 2 reaches 0.28 (16.8 s all-rows FA). OSDaR23 turnout clip 0/10 frames within 0.75 m at 30-75 m (solution band; held-out switch clip 10/4/4 of 10); diverging route not handled (#44) | R + X | H x M (wrong corridor) |
| Multi-track, stations, platforms | X: OSDaR23 stations; RailGoerl24 excluded scenes | Band merges adjacent tracks: 1.2-2.2 m off at 30-50 m (Ruebenkamp 1/10, construction 1-2/10 within 0.75 m); RailGoerl24 21/60 scenarios unusable for the same reason | X | **H x H** |
| Level crossings | none (one mapped agricultural crossing near T2) | Not tested; vehicle filter issue above; map prior may suppress objects at mapped crossings (row "map prior") | C | H x H |
| Bridges (over the track / track on a bridge) | R: road bridge; X: OSDaR23 under-bridge clip | Ride: no radar track on the bridge; blobs wider than 6 m ignored. OSDaR under-bridge band 10/10 to 100 m | R + X | L x M |
| Tunnels / underground | X: OSDaR23 underground approach (band only) | Band 0-2/10 within 0.75 m; exposure change and radar multipath not tested | X band only | M x H |
| Vegetation encroachment, track-side clutter | X: OSDaR23 vegetation clips | Band fine on single track; FA from vegetation untested beyond the ride's 110 unexplained camera events (`camera_fp.md`: none produced a row) | R + X | M x M |
| **Lighting** | | | | |
| Day, clear | R | person 434 m, FA 0 s | R in-sample | - |
| Overcast / low contrast | S | person 428 m, cov 0.92 (`suite_by_condition.md`) | S transform | L x M |
| Dusk | S | person 295 m, cov 0.52 | S (gain + gamma + noise) | M x H |
| Night with headlights | S | person 201 m, cov 0.36; scenes person 118 m, cov 0.22; scene A P2 lost | S (parametric cone, no real headlight optics, no artificial lights, no oncoming headlights) | **H x H** |
| Low sun, glare | S; X: RailGoerl24 backlight | person 403 m (S); backlight on corridor 0.95 (X) | S + X | M x M |
| Hard shadows (under bridges, trees) | none (real ride has a bridge shadow) | not isolated | R incidental | M x M |
| Tunnel entry / exit (exposure step) | none | not tested; auto-exposure lag of seconds is common | none | M x H |
| Oncoming headlights, signal lights, reflections at night | none | not tested | none | M x M |
| **Weather** | | | | |
| Rain | S | person 335 m, cov 0.78 | S (haze V 4 km + streaks + blur) | M x M |
| Fog | S | person 155 m, cov 0.30; scenes 93 m | S (depth haze V 800 m; radar unchanged, plausible) | M x H |
| Snow (falling, snow cover on rails) | none | not tested; snow-covered rails would remove the "Rail Track" band the whole camera stage depends on | none | M x H (ODD-dependent) |
| Dust, sand, smoke | X: OSDaR23 fire site (band only) | band fine 10/10 to 75 m | X single | L x M |
| Wet rails, reflections, puddles | none | not tested | none | M x M |
| Heat shimmer at long range | none | not tested | none | M x L |
| **Image quality** | | | | |
| Motion / defocus blur, JPEG | S | blur sd 1.2 + JPEG q50: person 277 m, cov 0.56 | S | M x M |
| Sensor noise | S (inside dusk/night) | see dusk/night | S | M x M |
| Dirty / wet lens, droplets, smudges, insects | none [measured in section 5: dirty lens, 16 / 30 % later person label] | not tested at planning time | none | H x H |
| Lens flare, ice on window | none | not tested | none | M x H |
| Over- / under-exposure | S partly (glare, night) | see above | S | M x M |
| Rolling shutter, vibration jitter | none (constant offsets only) [measured in section 5: shake, 13.6 s under alarm] | Horizon sd 3.7 px is the ride's own jitter (`params.py`); higher vibration at speed untested | R only | M x M |
| Dropped / delayed / out-of-order frames | none | Ride frames 164-234 ms apart, none dropped; injector delivers in order | none | M x M |
| Lower resolution / other lens | X: OSDaR23 (f 4609 px), RailGoerl24 (f ~913 px) | RailGoerl24 foot-row range 40 m -> 30-33 m, 80 m -> 47-57 m, cause unexplained (`railgoerl24_vp_check.md`); tolerances in pixels do not transfer (finding 11) | X | M x M |
| **Sensors and calibration** | | | | |
| Camera pitch drift (constant 0.25 deg) | S | v15: person 95 m, FA 40 s; v16 (now submitted): 430 m, 1.4 s (`suite_by_condition.md`) | S | **H x H** for v15, lower for v16 |
| Dynamic pitch (braking nose-dip, vibration, track irregularity) | none | v16 tracker uses a rolling median over 100 valid frames (~20 s), so steps and oscillations faster than that are not followed; untested | C | M x H |
| Roll 1.5 deg, yaw 0.5 deg | S | person 396 / 405 m, FA 0 | S | L x M |
| Radar dropouts / late detection | R: T1 stale < 361 m, T4 only < 109 m; S: transplants | Stale tracks kept 60 s (STALE_DROP_S; 10 s -> 96 FA frames, `sens.md`); late barrier only from 90 m; P4 (radar from 250 m) person 155 m | R + S (only the ride's 5 patterns) | M x H |
| Radar clutter / false tracks | S: scene A phantom; R: turnouts | Phantom track confirmed by an unrelated blob: scene A 41.6 s FA (46.2 %: phantom about 26 s, turnout 2 about 16 s), clean; under rain 27.6 s summed scenes (`suite_by_condition.md`) | S single phantom | **H x M** |
| Radar track ID swap / split / reuse | none | Not tested. A reused ID mixes two positions in the 15-sample median -> sd > 1.5 m -> object unconfirmed (silent loss); a split gives duplicate rows | C | M x H |
| Radar clock offset | R | fixed 0 ms; residual minimum -170..-10 ms (`DECISIONS.md` #2): 1.4 m at 8.5 m/s, but 7 m at 40 m/s | R | M x M |
| Complete radar outage | S: scene B P3 (no radar) | camera-only person first at 199 m, 0-200 m coverage 43/119, 1 ID switch, range up to 25 % off (`REPORT.md` s3; recomputed by audit AP2 from runs/synth_v15_scenB.csv, 25.7 %, no output file); non-persons never reported | S single | M x H |
| GNSS outage / position jump | none | GNSS position used only for the map prior; a jump of tens of metres moves the 8 m map gate onto a real object (row "map prior") | C | L x M |
| INS speed error / drift, INS gap | none | Odometer integrates INS speed; range of a stale track = s_obj - odometer, so a 1 % speed error over 60 s at 8.5 m/s is ~5 m; an INS gap is extrapolated with the last speed | C | M x M |
| Frame-to-INS latency | R | fixed 175 ms (150-200 ms measured, `params.py`) | R | L x L |
| Camera-to-antenna offset | R | unmeasured, assumed 0; camera-radar difference ~1.8 m (`DECISIONS.md` #8) | R | L x L |
| **Platform and operations** | | | | |
| Train speed above 31 km/h | none | All real and synthetic data at 0-8.5 m/s. Time constants are in seconds (confirmation 3 radar reports = 2.4 s, camera memory 6.6 s, camera-only 2.4 s): at 33 m/s that is 80 m, 220 m, 80 m of travel. Person class at ~430 m = 13 s at 120 km/h, below typical service braking distance (~700-1000 m) | none | **H x H** |
| Braking (deceleration, pitch) | none | not tested | none | M x M |
| Standstill and start (speed 0) | R | ride starts at speed 0 | R | L x L |
| Other vehicle / camera mount | X: OSDaR23, RailGoerl24 | needs its own lens model and surveyed targets (finding 11) | X | M x M |
| Real-time budget | R: live runs | submitted v16 on_frame median 322 ms (v15 290 ms; frame interval 200 ms); v17d 200.7 ms median, p95 203 ms, not submitted (`DECISIONS.md` #42) | R | M x M (lag = later detection) |
| Map prior (OSM structures) | R: one example | v15 removes 1.0 log-odds and the floor within max(8 m, 3 %) of a mapped structure: turnout FA 5.4 -> 0 s. A person under a mapped footbridge or at a mapped crossing gets the same penalty; set with T2's identity known (`DECISIONS.md` #36). Cost measured radar-only (#55): an object at a mapped structure is never alarmed, reported in 1-23 % of its no-map frames, silent over the last ~240 m | R single, L-tuned | M x H |
| More than 10 objects | C | rows sorted by confidence, cut at 10: in a cluttered station the lowest (possibly far, real) objects drop | C | L x M |
| Long-duration / restart behaviour | R: causality | causality identical at 4 cuts (`causality.md`); no test of a mid-line restart or hours of operation | R | L x M |

## 3. Weaknesses ranked by production risk

Risk = likelihood x severity for a person or obstacle on the track. Items 1-6 can each lead to a hazard that is
never alarmed.

1. **Moving objects are silently dropped by the radar path** (C, new). Every radar object must look still
   (sd of range + odometer <= 1.5 m over the last 15 measurements). A person walking along the track at 0.5 m/s is
   confirmed in only 9 % of reports, at 1.4 m/s in 1 %, an oncoming vehicle never; unconfirmed tracks produce no row
   at all, not even a caution. The camera-only path covers persons only, needs 10 of 12 frames at >= 20 px, and in
   the one synthetic test started at 199 m with 43/119 coverage. A trespasser walking along the line is the most
   common real casualty case. No test in the repo has a moving object (`REPORT.md` s4 says so). [Written before section 5; measured there radar-only, without a moving image paste.]
2. **Non-person obstacles do not raise an alarm** (S + X). The closed-vocabulary segmenter labels blocks, tripods,
   a drum inside 140 m and lying bicycles "Rail Track" (scene C: block and tripod never alarmed; RailGoerl24 lying
   bicycle 11 %). Radar alone caps at 0.27 and the camera's "nothing there" pushes it to the 0.16 caution. Road
   vehicles are worse by construction: the > 6 m width and > 2 x 1.7 m height rules exclude a truck broadside on a
   crossing from the candidate blobs. No vehicle, animal or long object (tree, beam) was tested.
3. **Lying, crouching and small people** (X). Lying recall 0.61 and the person cue needs >= 25 % of standing
   height; crouching 0.51 and children 0.32 on the corridor. Every child, group-on-track and lying scene of
   RailGoerl24 falls in the excluded geometry, so the end-to-end system has never been shown to see them.
4. **Speed is outside everything tested** (none). The ride is <= 31 km/h. The best case, person class at ~430 m,
   is 13 s at 120 km/h, shorter than service braking distance; time-based constants (2.4 s confirmation, 6.6 s memory)
   become 80-220 m of travel; a 170 ms clock error becomes 7 m. Mainline deployment is not supported by any evidence.
5. **Curves and multi-track areas break the camera corridor** (X). On curves the track leaves the image at
   Z ~ 0.3 R (57 m at R 190 m); in stations and at turnouts the band sits 1.2-2.2 m off the ego track at 30-50 m.
   The ride is dead straight and single-track, so the camera stage's main input (the band) is validated only where it
   is easiest. Corridor errors cause both misses (cue read in the wrong place) and false alarms (adjacent-track
   people).
6. **Night and fog** (S only). Person range falls to 201 m (night) and 155 m (fog), coverage to 0.36 / 0.30, and
   synthetic scenes to 118 / 93 m. The night model is a gain-and-cone transform: no real headlight beam, sensor
   response, light sources or oncoming headlights. No real night or weather footage exists in the evaluation.
7. **Camera-mount drift** (S). v15 has no drift tracker: 0.25 deg pitch takes person range
   from 434 to 95 m and adds 40 s of false alarms. v16 (submitted since 2026-12-09) fixes a constant offset but had not been
   tested on fast pitch changes (braking, vibration, track irregularity), which a 100-frame median cannot follow.
8. **False alarms from radar clutter plus bystanders** (S + X). A phantom radar track is confirmed by any blob in
   its foot-row window: 41.6 s of alarm in scene A (46.2 %; about 26 s the phantom, 16 s turnout 2); RailGoerl24 puts a bystander on the corridor 65 % of the
   time when someone stands near the track inside the window, and 36 % at 1.6-2.5 m off. Stations combine many radar
   returns, many people and a merged band, so false-alarm rates there are unknown and likely high.
9. **Map prior suppresses real objects at mapped structures** (R single, L-tuned). Bridges, footbridges and level
   crossings are where people and vehicles are; a person there loses 1.0 log-odds and the floor. One example,
   tuned with the turnout's identity known; with a hazard at a mapped structure tested radar-only on 2026-12-09 (DECISIONS #55: never alarmed, reported in 1-23 % of its no-map frames); camera-visible case and GNSS error untested.
10. **Lens contamination and exposure transients** (none). Dirty or wet windscreen, droplets, ice, tunnel exit
    over-exposure: not simulated [a static dirty lens and a constant exposure gain were measured in section 5; exposure steps were not]. A smudge over the far track would remove camera confirmation for every far object.
11. **Radar faults beyond the ride's five tracks** (C). Track ID reuse silently unconfirms an object; splits make
    duplicates; clutter density and dropout rates other than the ride's are untested [dropouts, outages, id swap and clutter measured in section 5; id reuse still untested].
12. **Clusters** (S). Reported once at the radar's range; a nearer invisible member makes the report 10 m too far.
13. **Range on another camera** (X). Foot-row range on RailGoerl24 is 17-40 % short at 40-80 m, unexplained;
    camera-only range up to 25 % off on our camera. Radar range on the ride is good (< 1 m).
14. **Real time** (R). The submitted v16 runs at 322 ms median (v15 290 ms) against a 200 ms frame interval (not a hard limit in the brief); v17d is at the budget, not
    under it.

**Untested conditions that matter most** (planning time; since measured in section 5: moving objects radar-only, beams across the track, a static dirty lens, radar dropouts and an id swap): moving objects with a moving image; road vehicles
and rail vehicles on the track; large animals; long objects across the track at real scale (a synthetic beam and branch were run); speed above 31 km/h;
real night; snow; wet lens and droplets; tunnel exposure steps; dynamic camera pitch; radar track ID faults; a hazard at
a mapped structure; INS/GNSS faults.

## 4. Top-10 proposed tests (each about one hour in this repo)

Shared recipe for image tests: add an object or scene to `eval/synth_objects.py` / `SCENES` in
`eval/inject_synth2.py` (or a condition to `eval/stress.py`), build the package locally, re-segment on the GPU server
with `eval/run_suite.py`, score with `eval/own_eval.py` / `eval/suite_table.py`. Tests 1 (radar part), 7, 8 and 10 run
on the cached segmentation and need no GPU. Write the pass bar before running, as was done for scenes C-G.

| # | gap | how to synthesise | metric and pass bar |
|---|---|---|---|
| 1 | Moving person along the track | In `inject_synth2.py`, let `s` be a function of time: paste the person cut-out at `s(t) = s0 + v t` per frame, and transplant T3 with the same `s(t)` (change `transplant` to evaluate `s_new` per report). Speeds +1.4 m/s (walking away), -1.4 m/s (towards), +3 m/s (running), s0 = 600 m. A radar-only version (no GPU) can run first by extending the check of section 1 to `perception.py` with cached segmentation | Pass: first alarm >= 200 m and 0-400 m coverage >= 0.8 for each speed, no duplicate IDs. Expected from section 2: fail (no confirmed radar object) |
| 2 | Person stepping onto the track late, inside or near the camera dead zone | Paste a person that appears at lateral 3 m and moves to 0 m over 2 s when the train is 150 m, 60 m and 30 m away; radar transplant of T3 that starts when the person enters the gauge | Pass: alarm within 2.4 s (3 radar reports) of entry, before range < 20 m at 8.5 m/s. Report time-to-alarm and range at alarm |
| 3 | Lying, crouching, child | New library entries: person cut-out rotated 90 deg (height 0.35 m, lying across) and squashed along the track (lying along: height 0.35 m, foreshortened length), crouching = lower 60 % scaled to 1.0 m, child = cut-out at scale 0.65. Radar T3. Positions 300-800 m, lateral +-0.5 m | Pass: each alarmed (>= 0.3) by 150 m and classed person by 100 m; report person m, cov 0-400. Compare with the standing paste at the same s |
| 4 | Road vehicle on a level crossing | Drawn objects (like `block()`): car broadside 4.5 x 1.5 m, van 5.5 x 2.3 m, truck broadside 10 x 3.8 m, dark and white variants, at s = 500 / 700 m, lateral 0; radar transplant of T0 (strong, from 1176 m) | Pass: first alarm >= 300 m and alarm kept to 30 m (cov 0-400 >= 0.9). Log whether the blob reached `candidates()` (the > 6 m and ratio > 2 rules) |
| 5 | Long and flat open-set objects, animals | Drawn: tree trunk across both rails (6 m x 0.5 m, bark texture, leaves), steel beam along the track (6 m x 0.3 m), rock pile 0.4 m, cow-like dark silhouette 1.4 x 2.2 m; radar T2 for low objects, T3 for the animal | Per object: share of the object's pixels labelled Rail Track by the segmenter (pass < 0.5), and first alarm (pass >= 200 m). Expected: absorption for the flat ones (as scene C), so this sizes the open-set gap |
| 6 | Bystanders plus radar clutter (station-like) | Scene with 6 person pastes at lateral 1.8, 2.2, 3, 4, 6 m at ranges 150-700 m, two of them with a phantom radar track (T2 transplant, nothing on the track) at their along-track position, and one real on-track person | Pass: FA s (>= 0.3) <= 2 s on the phantom/bystander positions, on-track person first alarm within 10 % of the clean value |
| 7 | Radar faults | No GPU: perturb `radar.json` of the ride and scenes A/F: (a) drop each measured detection with p = 0.3 and 0.5; (b) add 5 still clutter tracks at random s (T2 statistics); (c) give the near person's track a new ID halfway, and reuse a turnout's ID for it; (d) clock offset -300 / +300 ms. Run with `PERCEPTION_SEG=cache:` | Pass: person first alarm within 10 % of clean, 0 ID-switch-induced loss (coverage unchanged), FA s <= 2 s, range error median within 1 m. (c) is expected to fail (silent unconfirmation) |
| 8 | High speed | No GPU for the first pass: build a package that keeps every 5th frame of the ride and its cached segmentation, compresses all timestamps by 5 (frames 200 ms apart cover 1 s of the ride), multiplies INS `speed_mps` by 5 (42 m/s ~ 150 km/h) and keeps radar every 0.8 s by resampling the real ranges at the new times. Second pass on the GPU: add directional motion blur (kernel length from speed and row) | Report first alarm and first person range in metres and in seconds before arrival. Pass: person m >= 400 (no loss against the clean ride) and FA s not above clean. Also state the seconds before arrival next to a braking time; meeting a 1000 m braking distance is not expected |
| 9 | Dynamic camera mount | New `stress.py` conditions: pitch sinusoid 0.15 deg amplitude at 0.5 Hz and 2 Hz, a 0.3 deg step lasting 4 s (braking), a slow ramp 0 -> 0.4 deg over 60 s, and per-frame vertical jitter sd 5 px (vibration). Run v15 and v16 on the ride and scene F | Pass: person m >= 380, FA s <= 2 for v16; record the v15 numbers as the submitted baseline |
| 10 | Lens contamination, exposure step, map prior and INS faults | Image (GPU): `stress.py` conditions `lens_dirt` (8 static blurred semi-opaque blobs, one over the far track near the vanishing point), `droplets` (refraction disks), `tunnel_exit` (gain x4 clipped then recovering over 1.5 s at two times). No GPU: put a person paste (existing scene A frames) within 5 m of the mapped bridge position in `osm_infra.json`; shift GNSS lat/lon by 30 m; scale INS speed by 1.02; delete 3 s of INS | Pass: person m within 15 % of clean, FA s <= 2 s; the person at the mapped structure still alarmed by 200 m; range error of stale tracks < 3 m |

Tests not doable in an hour that matter as much: real curves and multi-track stations with a range-only radar
(needs a second ride; OSDaR23/RailGoerl24 cover only the camera), real night and snow footage, and a real moving
person on a test track. A second recorded ride on another line is the single most valuable next data set.


## 5. Measured results (2026-12-09, DECISIONS #47)

Sections 1-4 were written before these runs. Objects, positions, radar sources and conditions were fixed in
`eval/synth_objects.py`, `eval/inject_synth3.py`, `eval/stress.py` (QUALITY) before any was scored; nothing in the
solution was changed afterwards. Full tables: `eval/out/prod_table.md` (70 new scored runs plus the earlier suite runs, 114 package x solution runs in all; v15 = submitted, v16),
`eval/out/moving_radar_t*.md` (valid moving-object runs; the older `moving_radar*.md` are superseded, see below), `eval/out/radar_faults.md`. Columns: first row / first alarm (conf >= 0.3) / first
person label, in metres ahead; cov3 = share of frames 0-400 m ahead with an alarm on the object. v16 gave the
same numbers as v15 on every image test here except the old `pitch` and `dusk` conditions; the radar-fault and
moving-object checks ran v15 only.

**Object types** (synthetic pastes on the real ride; radar transplanted from a real track or absent):

| object | radar | row | alarm | cov3 0-400 m |
|---|---|---|---|---|
| adult person (ride, reference) | real | 802-946 | 427-444 | 1.00 |
| pole 2 m, 0.15 m wide | strong (T0) | 536 | 50 | 0.13 |
| rock (block x0.5) | ground (T2) | 656 | never | 0.00 |
| child (person x0.65) | person (T3) | 776 | 96 | 0.10 |
| beam 0.15 x 3 m across the track | weak (T4) | 89 | never | 0.00 |
| branch 0.6 x 2.5 m | weak (T4) | 90 | never | 0.00 |
| box 0.2 m | weak (T4) | 88 | never | 0.00 |
| pole / beam, no radar | none | never | never | 0.00 |
| child, no radar | none | 126 | 126 | 0.14 |

The camera adds evidence for anything that is not a standing adult only late: the child is labelled a person at 96 m
(126 m camera-only, no radar), the pole alarms at 50 m, the other objects never. A non-person object is reported only as far
out as the radar holds a still track on it, and never reaches the alarm threshold except the pole at 50 m. A child
(1.14 m tall) is labelled a person at 98 m on the sustained measure (96 m single-frame), against 272-278 m
sustained for the synthetic adults of scenes E/F (ROBUSTNESS.md; about 2.8 times later), but those are taller (scene F
pastes scaled 1.12 / 1.29, about 1.96 / 2.26 m) and the scene E person shares a radar track with a drum: there is no
lone 1.75 m synthetic adult control. Real people: 427-437 m. Camera-only: 126 m against 199 m for a synthetic adult
(1.6 times). Without radar the child is reported only from 126 m (an adult camera-only paste in an earlier scene from 199 m; section 2); pole and beam never. In scene I, noise adds 2.6 s and low resolution 0.4 s of low-confidence rows on no object (0.0 s clean). One camera-only
person alarm on no object (1.2 s, scene J, 83-84 s) is the only false alarm in scenes H-J; its cause was not checked.

**Image quality** (real ride; people = near / far person; baseline alarm 444 / 427, person label 437 / 427, tripod 1100; verdicts below use the person label, the planned metric):

| condition | people alarm m | people person-label m | people cov3 | tripod alarm m | FA s >= 0.3 |
|---|---|---|---|---|---|
| lowres (half size, upscaled) | 418 / 404 | 371 / 391 | 0.96 / 1.00 | 1110 | 0.0 |
| noise | 434 / 396 | 392 / 387 | 1.00 / 0.95 | 364 | 0.0 |
| jpeg20 | 393 / 398 | 378 / 394 | 0.99 / 0.92 | 442 | 0.0 |
| overexp | 425 / 428 | 418 / 427 | 1.00 | 363 | 0.0 |
| underexp | 418 / 392 | 393 / 386 | 1.00 / 0.97 | 353 | 0.0 |
| dirty lens | 392 / 388 | 367 / 301 | 0.90 / 0.73 | 1109 | 0.0 |
| overcast (earlier suite) | 469 / 386 | 469 / 385 | 1.00 / 0.88 | 363 | 0.0 |
| dusk (earlier suite) | 316 / 396 | 316 / 338 | 0.67 / 0.70 | 1157 | 0.0 |
| rain (earlier suite) | 790 / 856 | 323 / 346 | 0.79 / 0.78 | 1157 | 0.0 |
| blur + JPEG (earlier suite) | 280 / 311 | 280 / 311 | 0.70 / 0.69 | 1109 | 0.0 |
| **motion blur** | **95 / 154** | 95 / 154 | **0.33 / 0.42** | 236 | 0.0 |
| **shake** | 388 / 404 | 378 / 404 | 0.95 / 0.99 | 791 | **13.6** |
| fog (earlier suite) | 790 / 934 | 144 / 164 | 0.44 / 0.45 | 1157 | 0.0 |
| night (earlier suite) | 790 / 931 | 205 / 205 | 0.53 / 0.54 | 1157 | 0.0 |

FA s over all rows is 12.2 s in every new stressed ride package except shake (25.2 s) (12.4-12.8 s in the earlier fog and blur_jpeg ones) and 16.8 s in the clean one: re-encoding the frames
changes the low-confidence rows. Quality conditions are compared with 12.2 s; only shake (25.2 s) and the earlier
pitch condition exceed it.

On the synthetic objects (one placement each, so indicative only) most conditions cut further, though glare and
shake give an earlier single-frame child alarm than clean: the child alarm (96 m clean) disappears under dusk, fog,
night, jpeg20, noise, motion and underexposure and survives only under glare (285 m), shake (214), overexposure
(128), lowres (100) and dirt (63); on the sustained measure (4 of 5 frames, as in ROBUSTNESS) these are 281, 101, 118, 101 and
never (clean 98); the pole alarm disappears under motion and night.

Overcast on the ride moves the two people in opposite directions (near 437 -> 469 m earlier, far 427 -> 385 m later;
the mean hides it) and raises the tripod's 0-400 m alarm coverage from 0.49 to 0.87 (audit UU2).

**Person label on non-persons.** Rows labelled `person` (conf >= 0.3) that are not on a person: 0 on the clean ride,
but 14-179 under each of the eight new image conditions (overexp 14, underexp 45, lowres 50, noise 51, jpeg20 58,
motion 68, dirty 110, shake 179; own_eval `person_rows_not_on_person`, audits PP1, QQ1); in the earlier suite night
gives 0, rain 128 and pitch 202. In rain all 128 are on the tripod (audit QQ1); for the other conditions the target was
not checked (shake also has 13.6 s of turnout alarms, so not all of its rows need be on the tripod). Lighting and weather add false alarms in the synthetic cluster scene G (clean 0 s; overcast 3.2, rain 2.6, dusk 2.0,
fog 0.4 s; `eval/out/suite/v15__scenG__*`), not on the ride. The "robust for
adults" verdicts above hold for the people's ranges only; how other hazards are classed degrades under most
conditions.

**Radar faults** (real ride): dropping half the reports, an 8 s outage every 30 s and swapping two track ids change
first alarms by at most 19 m and add no false alarms. A +-0.5 s clock error moves alarms by up to 21 m, gives 0.4 s under alarm (+0.5 s) and doubles
the low-confidence rows (-0.5 s: 34.8 s). Six phantom still tracks give 143 s of rows (about 126 s above the 16.8 s baseline) and 14.0 s under alarm (rerun after audit V2 with the phantoms closing at
the INS odometer rate; the first run closed them at a fixed 6.7 m/s, two drifted and did not look still: 2.0 s,
kept in `eval/out/radar_faults_v1.md`).

**Moving objects** (radar-only variant of planned test 1; no moving paste; `eval/moving_radar_check.py`). A track
(id 90) copies the real near-person track T3 report by report (measured / stale pattern, RCS, range residual) and
moves at v. Valid runs (after audits V1, X1, Y1): the object appears 400 m ahead partway through the ride, at 40, 80
or 120 s, and at 80 s with three more offsets into T3's report pattern, 6 runs per speed
(`eval/out/moving_radar_t40.md`, `_t80`, `_t80_p10`, `_t80_p25`, `_t80_p40`, `_t120`). Share of frames 5-700 m
ahead with a row on the object:

| v | frames with a row on the object (6 runs, 4 distinct radar patterns) | rows last until, after appearing |
|---|---|---|
| 0 (control) | 192-260 frames, 96-97 % | whole time in range |
| +0.5 m/s | 39-47 frames (13-16 %; 20 % at 120 s, which has fewer frames left and is the run with the 7b alarm) | 9-11 s |
| +1.4 m/s | 4-8 frames (1-4 %) | 0-5 s |
| -1.4 m/s | 0-19 frames (0-8 %) | 0-5 s |

The percentage depends on how much ride is left after the object appears; the frame counts and durations do not.

A moving object gets rows only for the first seconds after it appears (0-5 s at walking pace, 9-11 s at
0.5 m/s), while its young track still passes the stillness test, and is then dropped. Inside 5-700 m no run reaches the alarm
threshold except the 120 s start, and there the cause is not motion: the **still control** of that run is also under
alarm, 133 frames (26.4 s first to last) at up to 0.98, as an "obstacle" (sources radar+camera) from 382 to 201 m,
142-166 m behind the two real people (then at 216 / 240 m) and about 86 m behind the real tripod, where nothing
stands (audits AA1, BB1, checked on `runs/moving/results_t120_v+0.0.csv`). Across all 9 still-control runs (audit KK2, checked on `runs/moving/results*_v+0.0.csv`, all ranges, not
only the 5-700 m scoring window), a single still phantom track is under alarm in 2 of the 9 runs (6 distinct placements; the 80 s placement was run
with 4 noise patterns): this one, and the 900 m start
(100 frames, about 20 s, 874 -> 748 m, up to 0.64, obstacle, radar+camera, with no object in front). So a lone still
radar phantom can be confirmed by the camera, with or without nearer objects. In the 120 s run the real tripod, about
86 m in front, changes too: paired with the 80 s control, 159 of its rows differ, confidence down by up to 0.18, 9
alarm frames lost; the people's rows and, in the 900 m run, the tripod's are unchanged (audit LL1). The phantom and the
tripod probably compete for the same camera evidence; the exact cue was not traced. The
row-band check in `eval/phantom_geometry.py` is not diagnostic (audit KK1: any nearer upright object within a range
ratio of about 4 passes it automatically; per the audit, the phantom lies in a person's row band in more frames, 148,
than it alarms in, 133; that count is not in the script's output). Elsewhere the still control's maximum inside 5-700 m is 0.16-0.24 across runs (CSV maxima 0.238 / 0.245 for the 300 / 500 m starts; beyond 700 m see 7b).
Earlier runs that started the copy before the first frame (`moving_radar_v1.md`, `moving_radar.md`, `_s300`,
`_s500`) cannot score a young track; their 0 % values are not a measurement of the steady state of a young track.
+3 m/s (23 % of frames in the gate, 6.7 m median error) and +-8 m/s were only run from the ride start: not valid.
The ceiling (frames with a report of the copy in the last 2.4 s) counts stale repeats; on measured reports it is
0.96-1.00.

### Weaknesses re-ranked on the measurements

| rank | weakness | measured | status |
|---|---|---|---|
| 1 | Moving objects | rows only for the first seconds after appearing (0.5 m/s: 39-47 frames, 9-11 s; walking pace: 0-19 frames, 0-5 s), then dropped; still control 96-97 % of frames | confirmed |
| 2 | Non-person objects | never alarm by 200 m (pole: 50 m); how far out rows start follows the transplanted radar track (rock with ground track: 656 m; weak track: < 90 m), not the object type; one placement each | confirmed |
| 3 | Children / small people | person label 98 m sustained vs 272-278 m for taller synthetic adults (about 2.8x; no lone 1.75 m control; real people 430 m), camera-only 126 vs 199 m; lost under 7 of 12 image conditions (8 of 12 on the sustained 4-of-5 measure) | confirmed |
| 4 | Motion blur | adult alarm 95-154 m vs 427-444 m | new |
| 5 | Fog / night / dusk / rain / blur+JPEG | person label 144-205 m (fog, night), 280-346 m (dusk, rain, blur+JPEG; 19-36 % later, fails the 15 % bar); radar keeps rows | confirmed (synthetic) |
| 6 | Camera shake | 13.6 s under alarm vs 0 | new |
| 6b | Pitch drift 0.25 deg (v15, submitted until 2026-12-09) | 39.6 s under alarm, person label 128 / 60 m; v16's drift tracker: 1.4 s, 414 / 443 m | known (ROBUSTNESS), fixed in v16 only |
| 7 | Radar clutter / phantoms | 14.0 s alarm, 143 s rows from 6 still phantoms | confirmed |
| 7b | Single still phantom radar track | under alarm in 2 of 9 runs (6 placements): 26.4 s at 382-201 m (up to 0.98, behind the ride's people and tripod) and about 20 s at 874-748 m (up to 0.64, nothing in front); labelled obstacle, radar+camera; cause not traced | new |
| 7c | Pasted objects (scenario A) | most likely the pastes create all 41.6 s of scenario A's false alarms (0 s with the original images; 0 s on re-encoded rides without pastes); the real near person's 'never alarmed' may be only a small delay cut off by the scenario's 400 m end (#53) | new, likely |
| 8 | Camera-only path | without radar: child from 126 m, adult from 199 m (earlier scene), pole and beam never | confirmed |
| - | Noise, JPEG, over/underexposure, glare | adults only: person label within 15 % of clean (planned bar); the tripod's first alarm falls from 1100 m to 353-442 m under noise, JPEG and exposure | robust for adults only |
| - | Lowres, dirty lens | lowres: near person label 15.1 % later, at the 15 % bar (borderline: 0.45 m, under one frame step); dirt: 16 / 30 % later, fails | dirt weak, lowres borderline |
| - | Radar dropouts, outages, swap of two ids | within 19 m, no new alarms | robust; the planned new-id / reused-id case is untested |

Still untested: speed above 31 km/h, real curves and multi-track, lying people, real (not synthetic) night, fog and
snow, and a real moving person.

**Baselines.** There is no control package that goes through the stress pipeline unchanged (`stress.py` re-encodes
every frame). Alarm and person ranges are compared with the clean ride; false-alarm seconds over all rows with
12.2 s, the level every stressed ride package shows. A re-encode-only control would remove this double baseline.

**Against the pass bars written in section 4** (the runs deviate from the plan where noted):

| planned test | run | result |
|---|---|---|
| 1 moving person (alarm >= 200 m, cov >= 0.8) | radar-only, T3 copy, no image paste | alarm bar not testable radar-only (the still control alarms in 2 of 9 runs, see 7b; the other runs reach 0.16-0.24 inside 5-700 m); coverage bar fails: rows for 9-11 s at 0.5 m/s and 0-5 s at walking pace, then none, vs 96-97 % of frames still |
| 3 child (alarm by 150 m, person by 100 m) | child = person x0.65, T3; lying/crouching not run | fail (96 m) |
| 5 open-set objects (alarm >= 200 m) | pole, beam, branch, box, rock; segmenter absorption not measured | fail for all (pole 50 m, others never) |
| 6 clutter (FA <= 2 s) | radar part only: 6 phantom tracks (plan: 5); bystander pastes not run | fail (14.0 s) |
| 7 radar faults (alarm within 10 %, FA <= 2 s) | drop 0.5 (plan 0.3 and 0.5); outage added; clock +-500 ms (plan +-300); id swap between two tracks replaces the planned new-id/reused-turnout-id case, which was expected to fail and is still untested; range error not reported | pass on first alarm (within 10 %) and FA s for drop, outage, clock and swap; clutter (b) fails (14.0 s); coverage and range error not measured |
| 9 dynamic mount (person >= 380 m, FA <= 2 s) | per-frame shake only | fail (FA 13.6 s; near person 378 m) |
| 10 lens / exposure (person within 15 %, FA <= 2 s) | dirty lens, over/underexposure | dirt fail (16 / 30 %), constant-gain exposure pass. Deviations: dirt used 6 random blobs, not the planned 8 with one over the far track; exposure used a constant gain, not the planned tunnel-exit step, which stays untested |

Tests 2, 4 and 8 and the INS and map-prior parts of 10 were not run.

**Pre-registration caveat.** The pass bars in section 4 were written by the planning agent before any test in
section 5 was built or scored, but no frozen copy or hash of them was kept, so this order rests on the session log
and file times only.

**Threshold-edge alarms.** First-alarm ranges in this section are single-frame. Some sit on scores just over the
0.3 threshold rather than on a camera detection: the tripod's 1100 m clean alarm and its 1157 m alarms under dusk, fog, night, rain and roll, and the 790 / 934 m fog, 790 / 931 m night and 790 / 856 m rain
alarms. Changes in the tripod alarm (1100 to 353-442 m) therefore measure that edge as much as the image condition;
the tripod verdicts are indicative only.

**Metric note.** REPORT section 4 quotes person ranges from the earlier robustness suite (ROBUSTNESS.md finding 3:
dusk 295, rain 335 m), which are means over the two people of the first sustained (4-of-5 frames) range; this section
quotes the single-frame first person label for the near / far person (dusk 316 / 338, rain 323 / 346 m). Both are
correct for their metric (audit TT3).
