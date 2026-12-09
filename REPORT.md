# Obstacles on the track ahead: radar-cued, camera-confirmed detection

## 1. Approach

**Radar first, camera second.** The radar sees the track out to ~1.2 km but cannot tell a person from a turnout:
it gives range only, and a turnout and the two people all have a median RCS of about 3 dBsm. The camera's rail mask
reaches ~415 m, and a person is 30 px tall only within ~260 m. So each radar track starts an object, and the camera
looks where the radar points. It confirms the object, classifies it, or ranks it down. This follows the radar-cued
designs in the literature review (SMART2, Elta/Alstom; `research/literature_review.md`).

Per frame (`solution/`; causal; injector data only):
1. **Radar tracks as still objects.** Odometer = INS speed integrated. Each measured report gives an earth-fixed
   position s = range + odometer, and the range at any later time is s − odometer(now). All five tracks fit a still
   object to 0.26–0.40 m. A track is confirmed after 3 measured reports. If the radar stops measuring it, the object
   is kept and its range keeps closing; the far person is shadowed by the near one from 361 m.
2. **Where to look.** For range Z at exposure time (frames lag the INS by ~175 ms), the foot row is
   v = v_h + F/Z, with F = 10994 px·m (calibrated, ballast plane). v_h moves with the INS pitch: a train on a grade
   sees the flatter ground ahead lower in the image. The gain, 59.8 px/deg, was fitted without labels on the INS path.
   On the people it cuts the row error from 3.3 to 2.4 px sd. The column is the centre of the followed rail band.
3. **Camera cues.** Mask2Former (Mapillary Vistas, pretrained) segments the frame. Blobs near the track (connected
   non-background and person segments) are matched to the radar objects by a jointly optimal one-to-one assignment
   (cost: foot-row misfit + height misfit vs a 1.7 m person at that range). Cues per object: blob seen and its class,
   a hole in the rail band behind it, extra rail width (turnout). A nearer blob covering the spot means
   "not observable", not "clear" (a rule never measured).
4. **Confidence.** Log-odds = prior (−2) + radar evidence (≤ +1, so radar alone tops out at 0.27) + camera evidence:
   a forgetting sum (0.97 per frame) of log P(cue | object) / P(cue | clear track), read from a fitted table
   (`solution/cue_llr.json`) per pixel size of a person at that range, discounted for correlated frames. A
   radar-confirmed object never falls below 0.16, also ≤ 60 s after the radar loses it (not at a mapped structure, #55): the camera ranks it down but cannot delete it
   (it may be thin or hidden). Class `person` needs built-up person evidence and confidence ≥ 0.3. **An alarm is
   confidence ≥ 0.3**; lower rows are cautions. The threshold was fixed before the final comparisons, but after
   development results at that level had been seen.
5. **Camera-only objects** (no radar track) need a person ≥ 20 px on the track in 10 of 12 frames, with the feet
   visible (not cut by the image edge).

The submitted code is v16. `evaluate.py` scored v11 once; v13's ride output is byte-identical to it (v13 only changes
held-out cases: the floor holds after the radar stops measuring, camera-only objects need the feet in view; #31–33).
v15 adds the OpenStreetMap prior (#35–37), v16 a camera-mount drift tracker (#41, #54); both give `results.csv`
`77488373…`; `evaluate.py` ran on neither.

## 2. Prepared artefacts (each in `DECISIONS.md` with what it was fitted on)

| artefact | what | from | how |
|---|---|---|---|
| `solution/calibration.json` | f·h, f, h, horizon, roll | all frames + INS, no labels | `tools/calib/` (feature tracks vs odometer, rail lines) |
| Mask2Former Swin-L, Mapillary Vistas | semantic segmentation | Mapillary Vistas (public) | Hugging Face weights, unchanged |
| `solution/osm_infra.json` | mapped track and 3 bridges (the one ahead is 4.8 m from turnout 2) | OpenStreetMap (Overpass, ride box) | `tools/osm/`; causal (current GNSS fix); penalty set knowing T2 (#35–36) |
| `band_width.json`, `horizon_drift.json` | v16 drift tracker: band width, reference offset | ride segmentation, frames 0–449, no labels | `eval/fit_*.py`, medians (#41) |
| `solution/pitch_row_model.json` | horizon shift per degree of INS pitch | hindsight INS path, all frames, no labels | least squares; checked afterwards on the people (who prompted it) |
| `solution/cue_llr.json` | cue likelihood ratios | **H0**: clear-track windows in frames 0–449 (labelled objects excluded); **H1**: synthetic people pasted into the same frames and re-segmented; per-size detection rate set to the two real people's (**in-sample**) | `eval/fit_cue_llr.py` |

## 3. Evaluation (ours; `evaluate.py` run once, on the v11 file, not on v15 / v16)

**Labels** (`eval/labels/`): a radar-blind sweep of every 8th frame found two people on the track, a surveying
tripod between the rails, turnouts and a road bridge, and nothing else. The people's positions come from camera foot
rows at 35–135 m; the radar agrees within 0.3–0.8 m. **Metrics** (`eval/own_eval.py`, per object, never pooled, with
file hashes; cited outputs use the pre-#51 sustained rule, the default; `--fixed-sustained` gives ~2 m less): first and first sustained (4 of 5 frames) detection, continuity, coverage per band with frame counts,
range error, ID switches, duplicates and seconds under false alarm, at confidence ≥ 0 (everything in the file) and
≥ 0.3 (alarms).

**Results on the ride** (submitted `results.csv`, v16 = v15 here; `eval/out/v15_live/`). Coverage = matched frames / frames with
the object ahead in that band.

| | near person | far person | tripod (on track) | turnouts (not hazards) |
|---|---|---|---|---|
| first row, any class | 802 m (radar) | 946 m (radar) | 1166 m | turnout 1 at 0.16; turnout 2 0.15–0.28 |
| first `person` row / first alarm (≥ 0.3) | 437 m / 444 m | 427 m / 427 m | – / 1100 m (7 of 321 frames beyond 700 m) | never ≥ 0.3 (v13: 359 m) |
| coverage ≥ 0.3: 0–100 / 100–200 / 200–400 / 400–700 m | 109/109, 72/72, 144/144, 27/179 | 91/91, 73/73, 146/146, 17/179 | 0/39, 85/85, 41/132, 0/201 | – |
| continuity, ID switches, duplicates | full, 0, 0 | full, 0, 0 | gaps at ≥ 0.3 | – |
| range error, median (p90 abs) | −0.4 m (0.6) | −0.8 m (0.9) | radar vs radar | – |

**False alarms: 0 s under alarm (≥ 0.3)** (in-sample: the map prior was set knowing turnout 2); 16.8 s (10.8 %) if every row counts; turnout 2 peaks at 0.278, 0.022 under the threshold.
AUC hazard rows vs the rest 0.92 in-sample (84 non-hazard rows); held out it fails: scenario A 0.53, B 0.08 (one mis-ranged person). Before the map prior (v13): 5.4 s under alarm (turnout 2 called a person), 103 s
all rows, AUC 0.88; the people's numbers are identical in both.

**`evaluate.py`, run once, on the v11 file** (v13 byte-identical; `eval/out/evaluate_py_final.txt`), agrees: first report 946.6 / 802.0 m,
as a person 427 / 437 m, continuous to the end, 100 % coverage at 0–700 m, no wrong pairings, ID switches or
duplicates, median range error −1.2 m (far) and −0.5 m (near). The 0.4 / 0.1 m differences from our errors are within
our camera-derived labels' ±1.5 m. **All of this is in-sample:** the cue table's detection rates and the choice among development versions v1–v17d were made on this ride (run history in `DECISIONS.md`).

**Held-out synthetic scenarios** (`eval/inject_synth.py`, `eval/eval_synth.py`): cut-outs of the far person
pasted into frames 0–449 with geometry from the INS path (grade and body pitch), JPEG re-encoded and re-segmented by
the same model, plus radar tracks resampled from the real tracks' noise, RCS and dropouts. The cut-outs differ from
those of the table fit; the background frames are shared.

| case (shaped v13 and #30; not otherwise tuned on) | first row | first ≥ 0.3 / as person | coverage ≥ 0.3 | verdict |
|---|---|---|---|---|
| P1 visible, radar | 576 m | 308 m / 308 m | 0–200 m all; 200–400 m 63/119 | detected, later than the real people |
| P2 lower body cropped (no occluder), radar stale < 350 m | 787 m | 466 m / never | 200–400 m 13/119; < 200 m 0/70 | **v11: dropped once stale**; v13 keeps it as a caution (0.16) in every frame (a development result: v13 was made for this case) |
| phantom radar track (nothing there) | 676 m | 360 m | 100–400 m 130/178 | **false alarm**: an unrelated blob confirms it |
| P3 no radar (camera only) | 199 m | 199 m / 199 m | 0–200 m 43/119, 1 ID switch | late; foot-row range up to 25 % off |
| P4 radar starts at 250 m | 236 m | 160 m / 155 m | 0–100 m all; 100–200 m 35/59 | detected |

Time under alarm (≥ 0.3) for v15 was 42 s (46 %) in scenario A and 18 s (20 %) in B, mostly the phantom track, turnout 2 in A
(16 s; 0 s with the original images: likely from the pastes, #53) and a mis-ranged camera-only person in B.

**The less biased estimate, and much worse than the ride;** only approximately held out (#30 was made for them). The pastes are fully opaque: at 60 % opacity no pasted person in scenes A/F/G is ever labelled a person (B10, PR #180), so these results hold only for clearly visible people.

**Other checks:**
- **Causality:** outputs up to time t are identical with and without later messages (cuts at 90/110/130/150 s;
  `eval/out/causality.md`).
- **Sensitivity** (v13 snapshot, pre map prior, in-sample; `eval/out/sens.md`): ±20 % on the hand-set values moves the people's first
  row by at most 7 m (only `REPORT_MIN_P` ×1.2: 802 / 946 → 797 / 940 m; first `person` row up to 16 m); alarm false-alarm frames 12–43 (snapshot 27; prior ×0.8: 81).
  `REPORT_MIN_P` above the 0.16 floor drops the people's 400–700 m coverage at confidence ≥ 0 from 1.0 to 0.3.
  **No INS-pitch horizon: 163 false-alarm frames, AUC 0.70** (added after seeing
  the foot rows). κ at 0.025 (twice its data value 0.013): 3 false-alarm frames, far person called a person
  22 m later. No 0.16 floor (camera veto): turnout rows 517 → 182 frames, people at 400–700 m covered 64 % / 78 %.
- **Leave-one-person-out** (same v13 snapshot; `eval/out/lopo.md`): cue table recalibrated on the other person only (far person held out only): first `person` rows
  (far 427 m held out; near 437 m not) and 200–400 m coverage unchanged, alarm false-alarm frames 15–34.
- **Camera without radar** (v11; `eval/out/camera_fp.md`): 110 unexplained events, 97 ≤ 0.8 s; none produced a row.

## 4. What is solid, what is not

**Solid:** radar-first reporting from 800–950 m with accurate range (five still tracks; errors ~1 m, within label
error); joint assignment of camera blobs to radar objects; the person class from ~430 m on the ride; causality, tested
(v16: clean ride only, tracker idle); the pitch-driven horizon (fitted without labels; v16 tracks slow mount drift).

**In-sample:** v1–v17d were all scored on these labels; 0 s under alarm came from a turnout-aimed change.

**Not real time:** v16 322 / 331 ms (median / p95, T4) vs 200 ms frames; v17d (#42) 201 ms but 33 wrong `person` rows.

**Weak, according to the held-out scenarios:**
1. A radar track with nothing in the image can be confirmed by an unrelated blob in the same image row. Beyond
   ~300 m, rows cannot separate objects tens of metres apart.
2. An object that the radar stops measuring and the camera cannot see stays only as a caution (v13) for up to 60 s, never an alarm; then it is dropped (untested).
3. Camera-only range from the foot row is poor beyond ~150 m (grade and pitch).
4. The tripod, a thin non-person obstacle on the track, is only intermittently above 0.3. Inside 100 m it is
   reported only as a caution (0.16), never as an alarm.

**Robustness suite** (`eval/ROBUSTNESS.md`, 48 packages): synthetic objects on real radar tracks, clusters, and the ride under 10 image / mount conditions. No lighting or weather condition creates false alarms on the ride (rain: tripod called `person` in 128 rows; scene G: 0.4–3.2 s); person range (mean first sustained) 434 m clean, overcast 428 (near earlier, far later), rain 335, dusk 295, night 201, fog 155 m. Synthetic block and tripod read as “Rail Track” (radar-only cautions); an open-set cue is the main gap. A 0.25° pitch drift cuts person range to 95 m; v16's drift tracker restores 430 m (false alarm 39.6 → 1.4 s, coverage near / far / tripod 0.88 / 0.80 / 0.77 → 1.00 / 0.87 / 0.20, clean 1 / 1 / 0.49; scenes 126 → 278 m vs 185 clean, mostly one cropped person (scene A's P2) seen from 485 m) (#38–41). **External data** (#43–45): unchanged on OSDaR23 and RailGoerl24 (39 scenarios with usable band geometry), on-track persons ≥ 30 px are seen 0.84–0.99 (all 0.44–0.75); it fails at stations and switches, on curves, for lying people and flat objects; range needs per-vehicle lens calibration. **Production tests** (#47; bars set beforehand, unfrozen; one placement per object): weak on moving objects (dropped within seconds), non-person objects (no alarm by 200 m), children (98 m), motion blur (95–154 m), shake (13.6 s), radar phantoms (six: 14 s; single phantoms, found later: 2 of 9 alarm, 20–26 s), lens dirt, low resolution (borderline); adults robust to noise, JPEG, exposure, radar dropouts (but 14–58 rows call a non-person `person`). **Not covered:** real night or weather, speed > 31 km/h, the antenna offset (assumed 0, #8). **Measured cost:** radar-only objects at mapped structures never alarm (#55). 
