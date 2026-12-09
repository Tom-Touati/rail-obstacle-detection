# Time sync, range geometry and range reference (questions of 2026-12-09)

Scope: three questions about the submitted solution (`solution/` = v16). Nothing in `solution/`, `results.csv`,
`REPORT.md` or `DECISIONS.md` was changed. `evaluate.py` was not read or run, and its surveyed positions were not used.
Everything new is under `runs/q_sync/`. All of it is label-free unless a line says **in-sample (labels)**.
Each section separates **exists** (already in the repo), **measured now** (new numbers from `runs/q_sync/*`) and
**proposal**.

Scripts (run from the package folder with `PYTHONPATH=runs/q_sync`): `common.py` (INS/radar loading, WGS84 local
frame), `radar_offset.py`, `radar_jitter.py`, `image_travel.py` (SIFT ground matches per frame pair → travel, CPU
~6 min), `frame_latency.py`, `stop_event.py`, `pitch_lag_k.py`, `pitch_lag_smooth.py`, `geometry.py`,
`label_bias.py`. Each one writes its output to a `.txt`/`.csv` file of the same name.

---

## 1. Can radar and camera be time-synchronised better?

### What exists
- `solution/params.py:17` `FRAME_LATENCY_MS = 175` and `:22` `RADAR_CLOCK_OFFSET_MS = 0`.
- `solution/tracking.py:122-123`: radar measurement time = `last_update_time_ms + offset`, and
  `s = range + odo(t_meas)`. `solution/perception.py:71-72,97`: `t_exp = time_ms - 175` is used **only** for the
  camera range at exposure (`z_cam`, used for associating image blobs) and for the INS pitch.
- **The reported range is `s_obj - odo(frame time_ms)`** (`perception.py:72,151`, `tracking.py:135`). The frame
  latency does **not** enter `range_m`. Only the radar offset does, through `s_obj`.
- DECISIONS #2: the radar offset residual is smallest between -170 and -10 ms (`eval/radar_explore.py:21-25`, MAD
  and RMS criteria). The frame latency comes from INS pitch vs image vertical shift, best lag 150/150/200 ms for frame
  gaps k = 1/2/3 on a 50 ms grid (`tools/calib/calibration.json` → `ins_pitch_in_image`).

### Measured now

**Radar clock offset (still-object consistency, label-free; `radar_offset.py`).** 554 fresh measurements from the
5 tracks (range > 3 m; repeated stale reports dropped). For each track, `s = r + odo(t+d)` minus its per-track
median.

| criterion | best d | value at best | value at d = 0 | value at d = -170 |
|---|---|---|---|---|
| RMS | -10 ms | 0.2937 m | 0.2938 m | 0.369 m |
| MAD | -165 ms | 0.221 m | 0.240 m | 0.221 m |
| linearised least squares | **-9 ± 9 ms** (1 sd, white noise) | resid sd 0.293 m | | |
| block bootstrap (20 s blocks, RMS) | median -10 ms, **90 % -50 … +20 ms** | | | |

- The old "-170 … -10" window is the spread between two criteria. The MAD curve is flat: 0.221 vs 0.240 m over
  170 ms, which is quantisation-like noise. The RMS/LS criterion has a clear minimum. Per track, the best d is
  -65 … +5 ms, so the tracks agree.
- **Observability.** The offset can only be seen through **speed changes**. At constant speed, `odo(t+d) = odo(t) + v d`
  shifts every s by a constant and cannot be detected. This ride brakes, re-accelerates and stops, so the
  within-track speed variance gives Σ(v - v̄)² = 1088 m²/s².
- **Effect.** With d = -9 ms instead of 0, s_obj moves by v·d = -0.03 … -0.08 m per track (speed at each track's
  last 15 measurements). The residual improvement is nil (0.2938 → 0.2937 m). At 8.5 m/s the 90 % interval
  (-50 … +20 ms) is -0.43 … +0.17 m of constant range bias. **Offset 0 is confirmed. Re-fitting it gains < 0.1 m.**
- **Per-message jitter (`radar_jitter.py`).** The residual's robust sd is the same at every speed: 0.37 / 0.39 / 0.36 / 0.35 m
  at 0-3 / 3-6 / 6-8 / 8-9 m/s, and at every range: 0.35 / 0.36 / 0.36 / 0.33 m at 3-100 / 100-300 / 300-600 / 600+ m.
  If it were timing jitter it would grow with speed. The 0.3 m scatter is **range noise, not timing**, and the
  implied jitter is ≈ 0 ms (it cannot be told apart from ~20 ms). For every fresh detection,
  `last_update_time_ms` equals the report `time_ms`. Reports come every 775-805 ms (p5-p95).
- The range scale is also clean: the joint fit `s = k·r + odo` gives k = 1.0000.

**Frame latency (label-free).** Three methods:

| method | result | precision |
|---|---|---|
| INS pitch vs image vertical shift (tools/calib per-pair dy, 5 ms grid; `pitch_lag_k.py`, `pitch_lag_smooth.py`) | raw maximum at 155 ms for k = 1, 2, 3 (corr 0.61 / 0.75 / 0.83). The correlation curve has a **50 ms saw-tooth**: frame times are 31 mod 50 ms and INS times 7 mod 50 ms, so lags where INS interpolation averages two samples (less noise) score higher. At 175 ms the samples align and the correlation is a local *minimum*. Smoothed over 50 ms the peak is **175 ms**. Pre-smoothing the pitch moves the peak to 140-185 ms (with 5-sample pre-smoothing to 80-85 ms, audit KA4, so the latency is less certain than ±25 ms; the reported range does not depend on it) | not resolved: 140-185 ms or, with 5-sample pre-smoothing, 80-85 ms; the INS 50 ms step limits it in any case |
| image travel per frame pair (SIFT ground matches, calibrated flat ground, free scale k ≈ 0.956 because most matches are ballast) vs INS odometer increment (`frame_latency.py`) | whole ride best L = 130 ms; bootstrap 90 % **80 … 340 ms**; RMS 6.08 cm at 130 ms vs 6.08 at 175 and 6.22 at 0 | weak: per-pair travel noise is 3-6 cm and the accelerations are only 0.2-0.5 m/s² |
| braking to a stop (INS < 0.05 m/s from 157.10 s; `stop_event.py`) | 50-165 ms depending on the window and on fixed vs free scale | weak (same noise) |

- **Frame receive jitter.** Frame `time_ms` vs a fixed 200.000 ms grid: robust sd 1.5 ms, p1-p99 -1.9 … +13.3 ms,
  max 36 ms (one late frame). The camera clock and the INS clock agree within 0.4 ppm (fitted period 199.9999 ms).
- **Effect.** A 25 ms latency error is 0.21 m of `z_cam` at 8.5 m/s (a 90 ms error, 0.77 m). The blob association tolerance is ±2 × 3.7 px,
  about ±7 m at 100 m. The pitch model averages pitch over 1000 ms (`tracking.py:62`). **Neither changes anything
  noticeable, and `range_m` does not depend on it at all.**

### Proposals (none needed for the submission)
1. Fit the radar offset with least squares, not MAD (the MAD curve is flat). It can be done causally online as
   `d = -Σ r₀(v - v̄) / Σ(v - v̄)²` once speed has varied. Gain on this ride: < 0.1 m.
2. Exposure time from the frame grid: `t_exp = t₀ + 200·k - L`, with t₀ the running minimum of `time_ms - 200·k`.
   This removes receive jitter (typically 1.5 ms, worst 36 ms, i.e. ≤ 0.3 m at 8.5 m/s). It only affects `z_cam`.
3. A sharper latency would need INS at a higher rate or the full 25 fps video. The frames available now cannot pin it down (candidate peaks 80-185 ms).

---

## 2. "range + odometer only makes sense if the odometer is measured toward the object?"

_Note (audits AB2, AB3): object positions in this section come from the hindsight labels (eval/labels/objects.json), so the chord table and pipeline check are in-sample; beyond the INS end (1129 m) runs/q_sync/geometry.py extends the track as a straight line, so chords for the far person and the tripod partly rest on that assumption, and cells printed 0.000 there mean 'not measurable', not zero._

**Precisely.** A range-only radar measures time of flight, which gives the **straight-line (slant) distance** r
from the radar to the reflecting point, whatever the beam direction. The odometer is **path length**
`∫|v| dt` (INS `speed_mps`, trapezoid integration, `tracking.py:28-45`). For a still object,
`dr/ds = -cos θ`, where θ is the angle between the direction of travel and the line of sight. So `s = r + odo` is
exactly constant only while θ = 0: straight track, object on the radar's path line, and no height difference.
For an object at along-track distance L:
- lateral or height offset y: `r - L = √(L² + y²) - L ≈ y²/2L`;
- curve of radius R: chord `2R sin(L/2R)`, so `r - L ≈ -L³/(24R²)`, and the object sits `L²/2R` off the tangent.

The error that matters is the **change** of (r - L) between the radar measurements that form `s_obj` (median of
the last 15, `tracking.py:93`) and the moment of reporting.

**Measured now, this ride (`geometry.py`; positions in a WGS84 local frame).**
- **Track geometry.** INS heading is 186.16-186.36° in every 100 m section. Curvature from the INS heading rate
  (100 m smoothing): |κ| median 6.9e-6, max 4.9e-5 1/m, i.e. R ≥ 20 km, which is noise level. The path deviates at
  most **0.49 m** from the straight line between start and end over 1129 m. The line is straight.
- **Odometer vs GNSS.** Start-to-end GNSS displacement is 1128.97 m vs odometer 1129.00 m. Per 100 m: 99.95-100.04 m.
  (A spherical-earth projection gave a false +0.38 % before WGS84 radii were used.)
- **Grade.** +9.2 m over 1129 m (0.81 %). The horizontal vs along-slope difference is 0.03 m at 1000 m.
- **Chord - arc for each labelled object** (object on the centreline at its radar s, antenna on the centreline):

| object | 1000 m | 400 m | 100 m | 30 m |
|---|---|---|---|---|
| person_near | -0.05 | -0.01 | +0.01 | +0.04 |
| person_far | -0.07 | 0.00 | +0.02 | n/a |
| tripod | -0.06 | 0.00 | +0.02 | n/a |
| turnout_2 | -0.12 | -0.06 | -0.04 | -0.03 |
| turnout_1 | n/a | -0.01 | -0.03 | -0.02 |

  All of these are at the level of GNSS noise (sigma 5-7 cm: ins.csv sigma_lat_m / sigma_lon_m, 5th-95th percentile 0.054-0.071 m over the ride; audit AB4).
- **Lateral offsets.** The camera's `lateral_m` for the persons is -0.2 … -0.7 m in `results.csv`. For y = 1.5 m the
  error is 0.011 m at 100 m, 0.037 at 30 m, 0.11 at 10 m and 0.22 at 5 m. A height offset of the same size (radar
  mount vs reflection point) behaves the same way.
- **The solution's own pipeline with exact chord ranges** (no noise, real radar measurement times, s_obj = median of
  the last 15, reported at 30-1000 m): error vs the true straight-line distance is **-0.05 … +0.04 m** for all 5 objects.

**Answer.** On this ride, projecting the odometer onto the line of sight or using along-track arc length changes
nothing measurable: < 0.05 m, against the 0.26-0.40 m still-fit scatter (DECISIONS #3), which is radar range noise (§1).
The concern is valid on curves. At R = 1000 m and L = 500 m, chord - arc = -5.2 m. At R = 500 m and L = 300 m it is
-4.5 m, and the object is 90 m off the tangent.

**Proposal for curved lines.** Keep the object's position as arc length on a track map (`s_obj` solving
`chord(s_obj - odo) = r`). Report the straight-line horizontal distance `chord(s_obj - odo_now)`, since the scorer
measures straight-line horizontal distance from the antenna. That removes both errors. Below ~10 m, add `y²/2L` if the
lateral offset is known. Neither is needed here.

---

## 3. Report GPS (antenna) distances or radar distances?

### What exists
- The scorer measures horizontal distance from the **GNSS antenna** (CLAUDE.md data notes). We report
  `s_obj(radar) - odo(time_ms)` (DECISIONS #8). This is the radar range carried forward by the antenna odometer, so it
  is **radar-referenced**. If the antenna sits Δ behind the radar, every reported range is **short by Δ, constant at
  all ranges and independent of time sync**. Sync errors (§1) add only v·d ≤ 0.1 m.
- `ins.csv` has no lever-arm information. The camera→antenna and radar→antenna offsets are unmeasured
  (`tools/calib/README.md:29,136`, REPORT "Not covered").
- **Documentation inconsistency (flag).** DECISIONS #7 and #8 and the description in `eval/labels/objects.json` say
  the radar is "1.6-2.1 m" (≈ 1.8 m) nearer than the camera labels. The current values in the same `objects.json`
  are `radar_minus_camera_m` = **-0.34** (near) and **-0.75** (far). The text looks stale. These files were not edited.

### Measured now
- **In-sample (labels), `label_bias.py`.** `results.csv` rows within max(5 m, 3 %) of a label at the frame time:

| label | median bias | sd | per band 0-100 / 100-200 / 200-400 / 400-700 m |
|---|---|---|---|
| person_near (camera label) | -0.34 m | | -0.39 / -0.35 / -0.50 / -0.27 |
| person_far (camera label) | -0.78 m | 0.11 | -0.78 / -0.78 / -0.78 / -0.67 |
| tripod, turnouts (labels = radar positions) | -0.20 … +0.03 m | | circular by construction |

  The 700+ m band of person_near is excluded: rows of person_far, 25 m behind it, fall inside the 3 % gate.
- The bias is constant over range, as a lever arm would be. But the person labels are **camera**-referenced
  (foot row + odometer at exposure). What they measure is **radar vs camera (0.3-0.8 m)**, not radar vs antenna.
  The camera F uncertainty (±1.5 %, about ±1.5 m at 100 m) covers this, so it is not significant.
- **Label-free options checked.**
  (a) INS geometry: there is no lever arm in the data.
  (b) GNSS events at the three OSM road bridges: sigma stays 0.054-0.075 m and the fix is `PQ_FloatSolution` for the
  whole ride, so there is no under-bridge signature to time against the camera.
  (c) A still object as the train passes it: the radar follows turnout_1 down to 2 m, but its absolute coordinate is
  needed. OSM has no switch nodes here, and its track line is 1.78 m from the INS.

### Recommendation
- **Keep the radar as the ranging sensor.** GNSS gives only our own position, not the object's. A "GPS distance"
  would still be radar `s_obj` minus the antenna odometer, i.e. the same number. The only open item is the
  longitudinal lever arm Δ (antenna behind the radar).
- Add one parameter, `RANGE_REF_OFFSET_M` (default 0, added to `range_m`), and document it. Set it **only** from:
  - the vehicle drawing or the data provider, or
  - an external survey: locate turnout_1/turnout_2 (switch toe or frog) on an orthophoto at 0.1-0.3 m ground
    resolution, take their along-track GNSS position, and compare it with the radar `s_obj` (932.86 / 1091.49 m).
    That gives Δ to about ±0.5-1 m and would be a documented prepared artefact.
  
  **Never** set it from `evaluate.py` output.
- Do **not** apply the -0.3 … -0.8 m camera-radar difference as an antenna correction: the camera is not the antenna,
  and the difference is in-sample and within the camera's uncertainty.
- **Likely size (assumption, not measured).** A roof antenna is typically 1-4 m behind a nose-mounted radar. The
  ranges would then be 1-4 m short. That shows directly in the range error. It does not break matching while
  Δ < ~4.5 m (our scatter is 0.1-0.3 m against a ≥ 5 m gate), so first detection and coverage are unaffected.
  Above ~167 m the gate is 3 % and grows.
- Mention the open Δ in the report as the dominant known bias of `range_m`. It is larger than every sync and geometry
  effect in §1-2 (all ≤ 0.1 m).
