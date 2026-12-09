# Strategy

Working plan for the `Perception` solution. Background and sources: `research/literature_review.md`.
Scope: static objects, daylight, one ride. Nothing here uses `evaluate.py` or the positions it holds.

## Pipeline

1. **Alert.** The radar raises most alerts: a confirmed track, still relative to the train's travel, at range R.
   The camera can raise its own alert from a persistent hole or deviation in the rail mask.
2. **Look at the spot.** Predict the track's range at the frame time (the train's travel since the radar report,
   plus the 150–200 ms frame latency). Map it to an image row: v = v_h + F/Z. Take the column from the rail
   mask (or the extrapolated track) and analyse a window around that point. The camera is fixed; "pointing" it means cropping.
3. **Clear big structures.** A strong, persistent return whose image bottom is above the rail row
   (bridge, gantry), or a Vistas structure label at that spot, lowers confidence. Large obstacles such as vehicles are
   visible from far away and stay obstacles.
4. **Obstacle or not, and where.**
   - Rail-mask hole (the mask resumes beyond it) or early end (the mask stops sooner than this frame's expected reach).
   - Width per row against the expected f·1.435/Z: too wide means a switch or a parallel track.
   - Bottom row against the rail row says whether it is above the rail or on the ground.
     (u − u_track)·Z/f says whether it is on the track or beside it.
5. **Identify** once the object is large enough in pixels (see tiers).
6. **Confidence** = sequential log-likelihood ratio, summed per radar report and per frame (Wald SPRT /
   existence probability). Two distributions feed it:
   - "no obstacle": the false-gap rate measured on clear track;
   - "obstacle": measured with synthetic injections.

A camera-only alert, with no radar track at that range, needs a higher threshold than a radar-cued one.

## What can be said at each distance

Tiers are set by **pixel size**, not by fixed metres, because visibility changes from frame to frame.
With f = 4655 px, a 1.7 m person is 32 px tall at 250 m, 16 px at 500 m and 10 px at 800 m.

| Tier | Roughly | Evidence | `class` reported |
|---|---|---|---|
| Radar only | beyond the camera's reach (≈450 m to 1.2 km) | radar existence probability; no camera veto possible yet | `obstacle` |
| Camera presence | person < ~30 px, inside the mask's reach (≈250–450 m) | mask hole/end, blob or anomaly score at the predicted row; structure veto | `obstacle` |
| Camera identity | person ≥ ~30 px (≈< 250 m) | person detector on an enlarged crop | `person`, `vehicle`, `animal`, or stays `obstacle` |

- `object_id` stays the same when the class changes (identity switches are scored).
- Open choice: report `person` earlier, with low confidence, since only `person` rows count in the scorer's
  person lines. Default is `obstacle` until identified.

## Data and models

| Use | Pick | Licence | Status |
|---|---|---|---|
| Rail mask | Mask2Former Swin-L, Mapillary Vistas (already run) | per model card | keep; crop to the horizon band for speed |
| Faster rail mask (real-time claim) | rail_marking (BiSeNetV2, RailSem19) | MIT | try on CPU |
| Class-agnostic anomaly in the corridor | RbA or Open-set-M2F (UNO/EAM), Swin-L M2F | MIT | offline test on the GPU server: do the people light up at 250–450 m? |
| Person identity, near | YOLO11n on an enlarged corridor crop (SAHI-style tiles if needed) | AGPL-3.0 | baseline; RailSafeNet's rail-trained YOLOv8s as an alternative |
| Injection cut-outs + detector check | RailGoerl24 (person-only rail frames), OSDaR23 | CC0 / labels CC0, sensor data CC BY-SA 3.0 DE | download a subset |
| "No obstacle" gap rate | OSDaR23 sequences, RailSem19, plus clear stretches of this ride | as above / research licence | run the same segmenter |
| Human RCS prior (shape only) | JRC pedestrian RCS library, RadarScenes | public / CC BY-NC-SA | shape of the likelihood, not thresholds |
| Track ahead, causal | INS heading/curvature extrapolation; OSM rail geometry optional | ODbL | OSM only with the user's OK (it sends ride coordinates out) |

Not used: TEP-Net (non-commercial weights, and the Vistas mask already works), CenterFusion/CRAFT (need radar angle),
TruckDrive, DB InfraGO, RAWPED (restricted), SynRailObs, MTP-Rail (no code).

Every artefact used during the run is documented in the report: what it is, its training data, and how it was made.

## Build order

1. Radar tracker with existence probability → `Perception` runs through `inject.py` end to end.
2. Per-frame camera visibility (expected reach) and the hole / early-end statistic along the predicted track.
3. Radar-cued window analysis: gap, extra width, structure above the rail row.
4. Synthetic injection harness (camera cut-outs + matching radar tracks): detection range and time to alarm.
5. Sequential log-likelihood confidence with the measured false-gap rate.
6. Person detector on near crops.
7. Optional: anomaly scorer, OSM track map.
