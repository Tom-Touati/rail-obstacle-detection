# Map-penalty side effect: a real radar-only obstacle at a mapped structure

Question: the v15+ map penalty (DECISIONS #35-#36; `solution/osm_infra.json`) removes 1.0 log-odds and the 0.16
radar floor from a radar object within max(8 m, 3 % of range) of a mapped structure. Does a real still obstacle that
only the radar sees, standing at a mapped bridge, then go unreported?

## 1. Pre-registration (written 2026-12-09 before any run of this test)

### Facts used to design the cases (from the code and data, no runs)

- Of the 3 mapped bridges, only one is ever ahead of the train: OSM way 55837996 (agricultural crossing), odometer
  1096.3 m (`tools/osm/osm_along_track.json`), 4.8 m beyond turnout 2 (T2, 1091.5 m). The two others (road bridge and
  footbridge near lat 32.097) lie about 110-125 m behind the start of the ride (the train runs south), so they are
  never ahead and cannot be tested on this ride.
- The radar RCS is not used by the confidence (`solution/tracking.py` stores it, `confidence.py` ignores it). A
  "strong return" can therefore differ only by its report pattern (measured/stale sequence, first-detection range).
- Expected arithmetic (no camera): prior -2.0 + radar cap +1.0 = -1.0 log-odds, p = 0.27 without the penalty (floored
  at 0.16 once confirmed); with the penalty -2.0, p = 0.12 < 0.15, and no floor. So with the penalty a radar-only
  object is reported only on frames where the camera adds at least +0.27 log-odds. Prediction: mostly unreported.

### Injected object

A synthetic radar track (id 90, object_id `r90`) is added to the real `radar.json`; frames and INS are unchanged. It is
a still object at odometer position S. Its report pattern (measured/stale, RCS, detected_count, track_age_s, range
residual about the donor's own still-object fit) is copied report by report from a real donor track, starting at the
radar report where S is at the donor's first-detection range (or at the ride start if that is earlier), and cycled if
the donor pattern ends before the train reaches S. Range = S - odometer(measurement time) + donor residual. Donors:

- `T2` (turnout-2 statistics: 127/134 reports measured, first at 806 m, RCS median 2.9 dBsm);
- `T0` (strong return: the tripod, 183/194 measured, first at 1176 m, RCS median 21.6 dBsm).

One injected track per run, so the copies cannot interact with each other (they can with the real tracks, as a real
object would). The camera sees whatever is really at S (at 1096.3 m: the bridge deck joint and turnout 2).

### Cases (all full-ride `inject.py` runs, dev segmentation cache, CPU)

| case | S (odometer m) | map | purpose |
|---|---|---|---|
| a-B | 1096.3 (real bridge) | real map (submitted v16 = `solution/`) | the side effect |
| a-C- | 1046.3 (bridge - 50 m) | real map | control: penalty must not act |
| a-C+ | 1146.3 (bridge + 50 m) | real map | control; CONFOUNDED: 4 m from person_near (camera sees a person there) and beyond the stop point (~1131 m), never passed |
| b-B, b-C-, b-C+ | same | penalty disabled: copy of `solution/` with an empty feature list in `osm_infra.json` | baseline |
| b-B-llr0 | 1096.3 | real map, `PERCEPTION_OVERRIDE={"INFRA_LLR": 0}` | splits the effect: floor loss only (the override cannot switch the floor off) |
| a-F600, a-F800 | 600, 800 | copy of `solution/` whose map has extra fictitious bridges at odometer 600 and 800 (lat/lon of the INS path there) | the same side effect where nothing real stands (camera sees clear track) |
| b-F600, b-F800 | 600, 800 | real map (no structure there) | baseline for the fictitious bridges |
| ref, ref-nomap | none | real map / penalty disabled | reference rows for side checks |

Each injected case runs with both donors (T2, T0).

### Measures (per run, on the injected object only, identified by object_id `r90`)

From the `inject.py` results: frames where `r90` is in the results; first-row range (truth range S - odometer at
the frame time); first range at confidence >= 0.3 (alarm); max confidence. From a debug replay of the same package
(`eval/run_debug.py`, same code): the confidence trace of `r90` including values below the 0.15 reporting threshold
(median p per range band 0-100, 100-200, 200-400, 400-700, 700+ m), frames confirmed, and whether `known_infra` was set.
Side check: `eval/own_eval.py` on the ride labels (people, tripod first-alarm ranges) against `ref`.

### Pass marks (fixed now)

- P1 (reporting, the safety requirement): at a mapped structure (a-B, a-F600, a-F800), with the penalty on, `r90` has
  a row in at least 90 % of the frames in which its baseline (b-*) has a row. Fail otherwise.
- P2 (first-report range): with the penalty on, first-row range >= 0.9 x the baseline's first-row range (a missing
  first row fails).
- P3 (gate specificity): at the controls a-C- (and a-C+, confounded), `r90`'s row count is within 2 % of the
  baseline's and `known_infra` is never set.
- P4 (alarm): no pass mark. A radar-only object reaches 0.3 only with camera support; the frames at >= 0.3 are
  reported for each case.
- P5 (no harm to the ride objects): with the copy present, the near/far person and tripod first-alarm ranges are
  within 5 % of `ref` (report only; the copy is a real extra object and may legitimately take camera evidence).

Expected (written before running): P1 and P2 fail at all three structure positions with both donors; P3 passes.

### What this test cannot do without the GPU (case c)

A camera-visible obstacle at a bridge needs new pixels: re-placing a real person's radar track at the bridge gives
radar without the matching image, which is not valid. The GPU test needed: paste a synthetic object (person, box,
pole, rock from `eval/synth_objects.py`) into the frames at odometer 1096.3 m on the track with `eval/inject_synth3.py`
style compositing (and at 600/800 m with the fictitious-bridge map), add its radar track (T2 and T0 patterns as here),
re-segment the pasted frames on the GPU server with the same Mask2Former model, and run real map vs empty map. Pass:
the camera raises the object above 0.3 at least from the range it does on clear track (scene H/I numbers), i.e. the
penalty costs at most the 1.0 log-odds it is meant to cost, and never the whole report.

## 2. Results (runs 2026-12-09, after the pre-registration above; nothing changed in between)

Driver `runs/map_penalty/run.py` (packages `runs/map_penalty/pk/`, results/debug `runs/map_penalty/out/`, own_eval
`runs/map_penalty/own_eval/`, tables `runs/map_penalty/summary.md`/`.json`). 24 full-ride inject.py runs, all ok.
Solution `solution/` (v16) unchanged; the no-map and fictitious-map variants are copies under `runs/map_penalty/`
that differ only in `osm_infra.json`.

### Injected object r90 (rows = frames where r90 is in results.csv; frames confirmed from the debug replay)

| case | frames confirmed | frames with row | first row m | first alarm m | frames >= 0.3 | max p | known_infra frames |
|---|---|---|---|---|---|---|---|
| a-B-T2 (bridge, map on) | 518 | **7** | **276** | - | 0 | 0.24 | 518 |
| b-B-T2 (bridge, map off) | 518 | 516 | 790 | 344 | 14 | 0.46 | 0 |
| b-B-llr0-T2 (floor lost, no -1.0) | 518 | 211 | 790 | 344 | 14 | 0.46 | 518 |
| a-B-T0 (bridge, map on) | 711 | **161** | 1073 | - | **0** | 0.28 | 706 |
| b-B-T0 | 711 | 710 | 1073 | 1064 | 177 | 0.48 | 0 |
| b-B-llr0-T0 | 711 | 405 | 1073 | 1064 | 177 | 0.48 | 706 |
| a-Cm-T2 / b-Cm-T2 (bridge - 50 m) | 508 / 508 | 507 / 507 | 787 / 787 | - / - | 0 / 0 | 0.26 / 0.26 | 0 / 0 |
| a-Cm-T0 / b-Cm-T0 | 673 / 673 | 672 / 672 | 1023 / 1023 | 1017 / 1017 | 182 / 182 | 0.56 / 0.56 | 0 / 0 |
| a-Cp-T2 / b-Cp-T2 (+50 m, at person_near) | 554 / 554 | 554 / 554 | 787 / 787 | 429 / 429 | 245 / 245 | 0.98 | 0 / 0 |
| a-Cp-T0 / b-Cp-T0 | 778 / 778 | 778 / 778 | 1123 / 1123 | 1113 / 1113 | 390 / 390 | 0.98 | 0 / 0 |
| a-F600-T2 (fictitious bridge) / b-F600-T2 | 369 / 369 | **5** / 368 | 576 / 576 | - / - | 0 / 0 | 0.25 / 0.25 | 364 / 0 |
| a-F800-T2 / b-F800-T2 | 501 / 501 | **5** / 499 | 776 / 776 | - / - | 0 / 0 | 0.26 / 0.26 | 496 / 0 |
| a-F600-T0 / b-F600-T0 | 369 / 369 | **5** / 368 | 576 / 576 | - | 0 | 0.25 | 364 / 0 |
| a-F800-T0 / b-F800-T0 | 501 / 501 | **5** / 499 | 776 / 776 | - | 0 | 0.26 | 496 / 0 |

Median p of r90 while confirmed, by range band 0-100/100-200/200-400/400-700/700+ m: a-B-T2 0.01/0.02/0.07/0.05/0.11
(baseline 0.16/0.16/0.17/0.16/0.25); a-F800 0.00/0.00/0.01/0.02/0.05 (baseline 0.16 in every band). The 5 rows at the
fictitious bridges are the first frames after confirmation, before the map has a direction of travel (known_infra not
yet set). At the real bridge the few rows come from frames where the camera evidence of the bridge/turnout (cam_lo up
to +0.85 / +0.94) lifts p above 0.15; from 240 m in, cam_lo falls to -2...-4 and p to 0.00-0.02 until the train is on
the object. The T0 and T2 donors give the same result at 600/800 m (both start at the ride start and saturate the
radar cap; their radar files differ).

### Pass marks

| mark | result |
|---|---|
| P1 reporting >= 90 % of baseline frames at a structure | **FAIL** everywhere: bridge T2 7/516 (1 %), bridge T0 161/710 (23 %), fictitious 600/800 m 5/368 and 5/499 (1 %) for both donors |
| P2 first row >= 0.9 x baseline | **FAIL** bridge T2 (276 vs 790 m). Formally PASS for bridge T0 (1073 = 1073 m) and F600/F800 (the 5 pre-direction frames), but these first rows are isolated: the object then disappears for the rest of the approach |
| P3 gate specificity at controls | PASS: a-Cm and a-Cp identical to b-* (same rows, same confidences), known_infra never set 50 m off the structure |
| P4 alarm frames (no mark) | map on: 0 at the bridge (baseline 14 for T2, 177 for T0); controls unchanged |
| P5 ride objects | PASS except the confounded +50 m control: near/far person and tripod first-alarm ranges 444/427/1100 m in every other case, as in `ref`. Two scoring artefacts, not effects: in Cp-T0 own_eval credits r90 (4 m from person_near) to person_near (first alarm 1109 m), and in Cp-T2/T0 (map on and off alike) the far person's first alarm moves 427 -> 404 m: r90 sits 4 m from person_near and 21 m from the far person, so it competes for their camera blobs or rows; not traced, and it is the confounded control, not a map effect. own_eval's false-alarm seconds include r90's own rows (it is not a labelled object), so those columns in `summary.md` are not comparable across injected cases |

Predictions partly held: P1 failed at every structure position; P2 failed only at the bridge with the T2 pattern and formally passed in the other 5 structure cases (with isolated first rows); P3 passed (audit MB1).

Provenance note (audit MB4): this file was created before run.py and the outputs, but edited again after them to add results; no frozen copy of the pass-mark section was kept, so it cannot be proven unedited.

### Verdict

The side effect is real and large, not marginal (0 alarms, rows in 1-23 % of the no-map frames, none over the last ~240 m). A still obstacle that only the radar sees and that stands within
max(8 m, 3 %) of a mapped structure is, with the submitted v16, never alarmed and reported only in 1-23 % of the baseline's
frames, never at alarm level, and never in the last 240 m before the train reaches it. Away from structures (50 m) the
penalty does nothing (P3). Both parts contribute: the floor loss alone (llr0 cases) already removes 59 % (T2) / 43 %
(T0) of the rows; the -1.0 log-odds removes the rest and all alarms. The data offer one real mapped structure, and it
is exactly where the camera sees a structure, so the baseline alarms at the bridge (14 / 177 frames) are partly the
very false alarms the penalty was made to suppress (DECISIONS #36); the fictitious bridges show the same loss where
the camera sees clear track. What this test cannot show is a camera-visible obstacle at a bridge (section 1, case c,
needs the GPU).

### Proposed fix (not implemented, not tested)

1. Keep the floor, keep the penalty: at a mapped structure apply the -1.0 log-odds but keep the 0.16 radar floor (or a
   distinct caution level, class `obstacle`, `sources` radar+map). Arithmetic: radar-only p stays 0.16-0.24 < 0.3, so
   the alarm false alarms the penalty removed stay removed (bridge T2 max p with penalty 0.24), while the object stays
   in the output on every confirmed frame. Cost: the sub-alarm rows on turnout 2 return (all-rows false-alarm time
   about 17 s -> about 100 s, ref vs ref-nomap). Test: rerun this suite (P1-P3) plus the ride and scenarios A/B.
2. Explain only what the map explains: apply the penalty only to a track whose position matches the structure and
   which appeared at the range the structure is normally first seen (a structure is detected from far; an obstacle
   placed later appears late or at a new position), and lift it as soon as the camera reports a non-structure blob
   (person/thing class) on the track at that range.
3. Longer term: learn per-structure radar signatures (RCS, first-detection range) on earlier passes of the line, and
   penalise only tracks that match the stored signature.

Recommendation: fix 1 is a two-line change with a predictable cost; it removes the safety hole (a silent miss) at the
price of caution rows, and keeps alarm-level false alarms at zero on this ride.
