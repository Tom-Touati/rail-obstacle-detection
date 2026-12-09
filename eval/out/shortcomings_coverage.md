# Shortcomings of the predictions and their GitHub issues

Written 2026-12-09. Scope: the submitted v16 (`solution/`, same ride output as v15) and the evaluated candidates
(v15, v16L, v17d, the vision-model / VLM candidates). Sources read: `REPORT.md` (sections 3-4), `eval/ROBUSTNESS.md`,
`eval/PRODUCTION_CONDITIONS.md` (rows rated H or M, failed or untested tests), `eval/out/open_problems.md`,
`eval/out/q_*.md`, `eval/out/magic_numbers.md`, `eval/out/map_penalty_side_effect.md`,
`eval/out/vision_compare_results.md`, `eval/out/q_vision_pilot.md`, `DECISIONS.md` finding rows, `reviews/eval_audit.md`
(method weaknesses only, not documentation fixes). `evaluate.py` and its output were not read.

Status: **full** = an issue states the problem with its key numbers; **partly** = an issue names it but lacks the key
numbers or bundles it; **covered (closed decision issue)** = no open issue tracked it, but a closed decision record
(#43 D43 / #45 D45) states it with numbers; **missing** = no open issue tracking it (closed decision records checked
2026-12-09, audit HA3). Every partly / covered (closed) / missing row now also has a new issue (C10-C31, #144-#165),
so after this review every row is covered.

| # | shortcoming | evidence (number, file) | issue(s) | status before this review |
|---|---|---|---|---|
| 1 | Moving objects dropped within seconds | 0.5 m/s: rows 9-11 s; walking pace 0-5 s vs still 96-97 % of frames (`PRODUCTION_CONDITIONS.md` s5) | #123 (C1) | full |
| 2 | Stale object kept as a 0.16 caution for 60 s, then dropped; untested | STALE_DROP_S 60 s; 10 s -> 96 FA frames (`REPORT.md` s4 weak 2; `magic_numbers.md` row 13) | #125 (C2) | full |
| 3 | Occlusion barely tested; `occluded()` never measured; P2 has no occluder | O2, O13, section 1.2 items 1-9 (`q_eval_honesty.md`) | #127 (C3), #96, #98, #100, #104, #107, #109, #111, #113 | full |
| 4 | Camera-only range poor beyond ~150 m; fixed confidence 0.6 | P3: first in-gate 198 m, up to 25.7 % off, 89 of 132 rows (67 %) at a wrong range (`q_camera.md` s1) | #129 (C4) | full |
| 5 | Frame latency not pinned down | candidate peaks 80-185 ms; bootstrap 80-340 ms (`q_sync_geometry.md` s1) | #131 (C5) | full |
| 6 | Not real time | v16 322 / 331 ms vs 200 ms; v17d 201 ms with 33 wrong `person` rows (`REPORT.md` s4, DECISIONS 42) | #133 (C6) | full |
| 7 | Pastes look easier than real people | blob-seen rate tier 3 0.38 vs 0.06, tier 4 0.70 vs 0.33 (`q_eval_honesty.md` s3) | #135 (C7), #115 (B10) | full |
| 8 | Turnout suppression rests on a coincidence; diverging routes not followed | bridge 4.8 m from T2; v13 5.4 s alarm; OSDaR switch 10/4/4 of 10 (`PRODUCTION_CONDITIONS.md`) | #139 (C9) | full |
| 9 | Phantom radar track confirmed by an unrelated blob | scen A 41.6 s; single phantom 2 of 9 runs (26.4 s, ~20 s); 6 phantoms 14.0 s; P(blob given empty) 0 in fit vs 10-26 % in frames >= 450 (`q_camera.md` s4; DECISIONS 50) | #70 (A2), #72 (A3), #82 (A8), #102 (B4) | full |
| 10 | Tier-0 width cue alarms a phantom at 874-748 m | n = 17 H1 sample, up to 0.64 (`q_camera.md` s4) | #70 (A2) | full |
| 11 | Map prior silently drops radar-only obstacles at mapped structures | rows in 5-161 vs 368-710 frames, never alarm; silent last ~240 m (`map_penalty_side_effect.md`; DECISIONS 55) | #68 (A1), #119 (B12), #111 (B8) | full |
| 12 | Strong radar return (RCS) unused | tripod 21.6 dBsm treated like 3 dBsm tracks (`q_objects.md` s4) | #78 (A6) | full |
| 13 | Antenna-radar offset range bias | unmeasured, likely 1-4 m (assumption); radar vs camera 0.3-0.8 m (`q_sync_geometry.md` s3) | #84 (A9) | full |
| 14 | Range + odometer wrong on curves | ~5 m at 500 m on R 1000 m (`q_sync_geometry.md` s2) | #86 (A10) | full |
| 15 | 49 of 88 constants tuned on the ride or hand-set (incl. cumulative CONFIRM_N vs cited 3-of-4; scorer gate in foot-row tolerance; BACKGROUND list; 6 m width rule) | `magic_numbers.md` | #94 (A14); high-impact ones also #74, #88, C10 #144, C22 #156 | full (umbrella) |
| 16 | Unstable blobs confirm phantoms; no persistence cue | AUC 0.75-0.78 in-sample (`q_camera.md` s2) | #80 (A7) | full |
| 17 | Small / far persons: baseline recall 0.66 at 14-30 px (held out); all vision / VLM candidates failed | `vision_compare_results.md`; `q_vision_pilot.md` | #88 (A11), #90 (A12), #121 (B13), #142 | full |
| 18 | Vehicles (car, truck, rail vehicle) dropped by size rules; untested | > 6 m wide dropped, > 2 x 1.7 m not a candidate; `thing|hi` worth 0 (`q_objects.md` s2) | #74 (A4), #76 (A5), #117 (B11) | full |
| 19 | Non-person obstacles never alarm (closed-vocabulary absorption) | pole 50 m, rock / beam / branch / box never; drum 0.98 -> 0.16 at 100 m; lying bicycle 11 % (`PRODUCTION_CONDITIONS.md` s5; `ROBUSTNESS.md` f1, s4) | #74, #76, #88, #117 (fixes / tests) | partly -> **#144 (C10)** |
| 20 | Animals, small animals | Ground Animal only a generic blob; squirrel never segmented (`PRODUCTION_CONDITIONS.md` s2) | #76 (A5) | partly -> **#144 (C10)** |
| 21 | Overhead hazards, long objects across the track | no foot row; beam / branch never alarmed (`PRODUCTION_CONDITIONS.md` s2, s5) | none | missing -> **#144 (C10)** |
| 22 | Real tripod alarmed only intermittently; 0/39 inside 100 m, 0/201 at 400-700 m | `REPORT.md` s3, s4 weak 4; `q_camera.md` s2 (50 of 758 frames) | #78 mentions tripod RCS only | missing -> **#145 (C11)** |
| 23 | Children / small people late | child person label 98 m vs 272-278 m; camera-only 126 m; lost under 7 of 12 conditions (`PRODUCTION_CONDITIONS.md` s5) | #137 (C8) | partly -> **#146 (C12)** |
| 24 | Lying, crouching, crossing people | lying recall 0.61, e2e untested; crouching 0.51; crossing 0.58 (`ROBUSTNESS.md` s4) | none open; stated in closed decision record #45 (D45) | covered (closed decision issue) -> **#147 (C13)** |
| 25 | Motion blur | alarm 95 / 154 m vs 444 / 427 m, cov3 0.33 / 0.42 (`PRODUCTION_CONDITIONS.md` s5) | #137 (C8) | partly -> **#148 (C14)** |
| 26 | Camera shake; dynamic pitch untested | 13.6 s under alarm, 179 wrong `person` rows; 100-frame median (`PRODUCTION_CONDITIONS.md` s2, s5) | #137 (C8) | partly -> **#149 (C15)** |
| 27 | Night, fog, dusk, rain (synthetic only) | person 201 / 155 / 295 / 335 m vs 434 m; cov 0.36 / 0.30 / 0.52 / 0.78 (`ROBUSTNESS.md` s2) | #137 (C8) | partly -> **#150 (C16)** |
| 28 | Dirty lens fails; wet lens, snow, tunnel exposure step, oncoming headlights untested | person label 16 / 30 % later, 110 wrong `person` rows (`PRODUCTION_CONDITIONS.md` s5) | none | missing -> **#151 (C17)** |
| 29 | `person` label on non-persons under degraded images | 14-179 rows per condition, rain 128, pitch 202, clean 0 (`PRODUCTION_CONDITIONS.md` s5) | #133 mentions v17d's 33 only | missing -> **#152 (C18)** |
| 30 | Stations / multi-track: band on the wrong track; bystanders put on the corridor; 10-row cap | band 1.2-2.2 m off, 0-2 of 10 frames; bystanders 65 % / 36 % (`ROBUSTNESS.md` s4) | #139 (switches only); stated in closed decision records #43 (D43, wrong-track band) and #45 (D45, bystanders) | covered (closed decision issue) -> **#153 (C19)** |
| 31 | Curves: track leaves the 17 deg view at Z ~ 0.3 R | 57 m at R 190 m; ride heading range 0.4 deg (`ROBUSTNESS.md` f9) | #86 (range only); stated in closed decision record #43 (D43) | covered (closed decision issue) -> **#154 (C20)** |
| 32 | Speed > 31 km/h untested; time constants in seconds | 430 m = 13 s at 120 km/h vs 700-1000 m braking (`PRODUCTION_CONDITIONS.md` s2-3) | none | missing -> **#155 (C21)** |
| 33 | Radar clock error grows with speed | +/-0.5 s moves alarms up to 21 m; 7 m at 40 m/s (`PRODUCTION_CONDITIONS.md` s2, s5) | #92 (A13) | partly -> **#155 (C21)** |
| 34 | Far objects stay cautions; 0.3 alarm only 0.03 above radar cap 0.27 (margin effect) | 400-700 m alarm coverage 27/179, 17/179 (`REPORT.md` s3; `ROBUSTNESS.md` f4) | #94 (A14) names the margin | partly -> **#156 (C22)** |
| 35 | Clusters reported once; hidden nearer member -> 10 m too far; person behind never reported | scene G 3 of 7 labels; G3 never (`ROBUSTNESS.md` f5; `q_eval_honesty.md` O6) | #98 (B2, external test) | partly -> **#157 (C23)** |
| 36 | Without radar only standing people; late radar | barrier from 90 m though visible from 350 m; gate 63 m at 300 m; scene J 1.2 s unexplained (`q_camera.md` s1; `ROBUSTNESS.md` f6) | #129 (range only) | missing -> **#158 (C24)** |
| 37 | Held-out confidence ranking fails; false alarms on clear track | AUC 0.53 / 0.08; 42 s / 18 s under alarm; ride 16.8 s all rows, turnout 2 at 0.278 (`REPORT.md` s3) | #70 (cause only) | missing -> **#159 (C25)** |
| 38 | Evidence is in-sample (one ride, two people, one label viewer, no fresh scenario set) | `REPORT.md` s2-4; audit final summary items 1, 2, 7 | #94 (constants only) | partly -> **#160 (C26)** |
| 39 | Camera range does not transfer to another lens | RailGoerl24 40 m -> 30-33 m, 80 m -> 47-57 m, cause unexplained (`ROBUSTNESS.md` s4, f11; audit E3) | none open; stated in closed decision record #45 (D45) | covered (closed decision issue) -> **#161 (C27)** |
| 40 | v16 drift tracker side effects; only partly held out | tripod 0.49 -> 0.20; scene A 42.2 s; frames 0-449 (`ROBUSTNESS.md` f2; audit AE1) | none | missing -> **#162 (C28)** |
| 41 | Radar track-id reuse / split | expected silent loss / duplicates; test 7c not run (`PRODUCTION_CONDITIONS.md` s2, s5) | none | missing -> **#163 (C29)** |
| 42 | INS speed error, INS gap, GNSS jump | 1 % speed error ~5 m over 60 s; INS / map parts of test 10 not run (`PRODUCTION_CONDITIONS.md` s2) | none | missing -> **#164 (C30)** |
| 43 | Object entering the track inside the camera blind zone (< ~28 m) | test 2 not run; tripod 0/39 at 0-100 m (`PRODUCTION_CONDITIONS.md` s2) | none | missing -> **#165 (C31)** |
| 44 | Latch (v16L) would fix drum demotion but locks in phantoms | +16 s FA under rain / dusk (DECISIONS 40) | #144 (C10) mentions it | covered by C10 |
| 45 | Radar outage while the camera is degraded | untested (`q_eval_honesty.md` s1.2) | #113 (B9) | full |

Totals: 45 shortcomings. Before this review 19 were fully covered (rows 1-18 and 45), 10 partly (rows 19, 20, 23,
25-27, 33-35, 38), 4 covered only by closed decision issues #43 / #45 (rows 24, 30, 31, 39) and 11 missing (rows 21,
22, 28, 29, 32, 36, 37, 40-43); row 44 is a finding about a rejected
candidate, now stated in C10. 22 new issues were opened: #144-#165 (C10-C31).
