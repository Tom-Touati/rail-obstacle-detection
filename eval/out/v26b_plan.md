# v26b plan (2026-12-11), frozen before anything is scored on the test material

A new, separate candidate; the FAIL of v26 stands. **Scope:** v25 + one thing: a blob of missing rail that stays at one place on the line becomes an object of its own, without radar, with a fixed confidence of 60 %
(as v25's camera-only person). The blob adds nothing to radar objects (`V26_RADAR=0`). It gives way only where v25 already raises an alarm at that place.

## Rule (set on DEV, now fixed; code hash below)
Blob from the rail probability (below 0.8) on the carried track line; score at least 0.024; seen in at least **6 of the last 10 frames** at one place (odometer), while the train moved at least 2 m; judged to 200 m. New since v26:
* the track line is not moved while the train stands (a passing locomotive had bent it at a switch in recording 54, 80 s of false object);
* the foot is taken where the dip reaches half of its depth (its blurred rim lies 1-5 rows nearer, up to 12 m at 160 m); the place is the median of the last 10 sightings. No distance correction is fitted on the scenes.

## What was looked at first (rule 6): 24 zoomed images, `eval/v26c_errors.py`
Misses, 21 images: network fully sure it is rail over block (2), rock, tripod, branch (3), person lying at 17-22 m (2) = 9; a dip that is there but too weak or too thin: bicycle at 15-20 m (2), ladder at 18 m, box on rail at 19 m, wheelchair at 23 m, person lying at 12 m, beam at 54 m, pole (8 cm wide) = 8;
clear hole, object not counted because the place jumped: bicycle (2), ladder at 15 m, barrier behind person and drum = 4. False, 3 images: one is the bicycle itself, 3 m off; two are the bent line at the switch of recording 54 (fixed).

## DEV (all seen before): scenes C, D, G, H, I; clear ride 60-340; outside **sequences** with carried line: RailGoerl24 recordings 11, 12, 13, 14, 46, 48, 54, 55 (12.6 min, 642 m)
There is no odometer in RailGoerl24: the travel between frames is measured from the ballast texture seen from above (`eval/v26c_odo.py`); recordings that run backwards are played in reverse; 1 or 2 frames per second. Ranges scale with the lens (40 m there = 200 m in our camera).
Result over N in {5, 6, 8} x score limit in {0.01, 0.024, 0.05}: no false place in any setting, outside and on the clear ride; N = 6 and 0.024 is the middle of the grid.
Found on DEV outside (v25 none): box 13 m, bicycle 21 and 6 m, wheelchair 17 m, ladder 8 m, person lying 9 and 15 m; the branch never. Scenes: beam never to 123 m, box never to 159 m, barrier 76 to 145 m, child 85 to 128 m; place error 90 % within 2.5 m below and 9 m above 100 m.

## Test faults of v26, corrected
* OSDaR23 sequence 18 (impossible track line) is not used: 10 pictures of one second carry no history. The locomotive pictures of recording 54 are DEV now and nothing stands there within the judged range.
* **Plane of the pasted objects:** all of them (beam, box, barrier, drum, persons) go through the same `place()` and stand on the rail-top plane: measured foot rows are 0 px off that plane and 1.4 px off the ballast plane. The solution reads foot rows on the ballast plane, so camera-only distances come out
  4 % too far in every scene (5 m at 120 m, 6 m at 155 m). In scoring, camera-only distances of both systems are divided by 1.04 in the scenes. This does **not** explain the "13 m off" of v26 (that box was 13 m too *near*, from the blurred rim; corrected for the plane it was 18 m); it does explain about half of the beam's +10 m.
* On the real ride foot-row distances come out about 10 m too near at 100-200 m (main conversation, N14). Nothing is tuned on that.

## Test, once
* **Our camera:** scenes E, F, J through `inject.py` (far crop off). Seen of them before: the N13 doubt picture of scene J (its beam leaves a trace), the error look that names barrier F and beam J as v25 misses. No v26 output.
* **Outside sequences not used so far:** recordings 57 (forward to a closed gate across the track, then back; curves and switches), 43 (person lying), 47 (nothing on the track). Seen: thumbnails and, for the gate, zoomed pictures to read its foot rows. No v26 output. Places: `eval/labels/v26c_objects_check.json`.

An object counts as alarmed if a row with confidence 0.3 or more lies within max(15 m, 10 %) of it in the scenes, max(5 m, 3 %) outside (place error is judged on its own); steady = 8 of the last 10 frames in the scenes, the first row outside (the blob object is already a steady one). The 5 m / 3 % rule is reported beside it.
A false alarm is a blob-object row farther than that from every object. Clear running = moving time.

**Pass marks (all four):**
1. At least 2 objects of scenes E, F, J without a v25 alarm, or with a later one, get a steady alarm at least 20 m farther than v25, none is nearer than v25 (2 m slack); and outside at least 2 of the 3 (gate forward, gate back, person in 43) are found at 8 m or more.
2. New false-alarm time: our camera at most 5 s per 10 min beyond v25's, outside at most 10 s per 10 min of moving time. Switches (real ride switch 1 in the scenes, switches of recording 57) are listed separately.
3. Place error of blob objects: scenes, 90 % within 5 m below 100 m and within 12 m above; outside, 90 % within 3 m.
4. Switched off, the output is byte-identical to v25 (ride and one scene).
If it passes: scenes A-J and the ride, report-only. The 83-package suite only through the main conversation.
