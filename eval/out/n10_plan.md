# N10 plan: keep the far alarm on (one page, frozen before any candidate is scored)

**Problem.** v25 alarms on the ride's persons from 684 / 655 m, then drops out: on in 40 / 26 % of the frames at 400-700 m. v25 adds its crop term from
scratch in every frame, on top of a whole-frame sum that sinks for far objects.

**Step 1, diagnosis (report only on the ride; the same table on DEV).** Every frame after the first steady alarm with the alarm off gets one cause:
(d) crop score over v25's threshold, but the credit went to another echo; (c) credit given, confidence still under 0.3 because the whole-frame sum is too low;
(b) score under the threshold now, but over it in one of the last 10 frames (2 s); (a) score under it for longer. Next to that, what each repair alone would switch on.

**Data.** Scenes A-J with pasted objects and simulated radar (clean and the stress versions), v25's stored crop maps, CPU replay of the unchanged v25 code (checked: rows equal).
- DEV: A, F (4 persons), C, H (no person). CHECK: B, E, G, D, I (6 person echoes).
- False echoes: the labelled ones (A phantom, C ground, D beside) and invented echoes on empty track in C, H (DEV) and D, I (CHECK): scene A's phantom track moved to
  another place, crop map cut from the stored map of the nearest track. Frames where one of the ride's persons (nearer than 800 m) falls in the row gate of a false echo are left out,
  and so are all echoes beyond s = 1000 m (the ride's own objects).
- Score steps and the whole-frame detection rate per pixel size: DEV half of v25's FAR windows (video and cut-out persons, clear places; no ride persons).
The ride chooses nothing.

**Number that decides.** Steadiness = share of frames with a row of that echo at confidence >= 0.3 between its first steady alarm (4 of 5 frames) and 100 m; 0 if it never alarms;
mean over person echoes. A change is accepted on DEV only if
1. steadiness rises by >= 3 points, 2. false-alarm seconds (all false echoes, conf >= 0.3) are not above v25's, 3. the share from 700 m (or radar confirmation) to 100 m does not fall
(so a later first alarm cannot buy steadiness), 4. non-person obstacles lose <= 3 points of their alarm share, 5. clearing time: an alarm held up by the crop only is off within 5 s once the crop shows nobody
(13 px and larger; simulated from the highest possible evidence). CHECK is read once per accepted change; it must show 1 (> 0) and 2, else the change is dropped.

**Changes, one at a time, at most 6 iterations.**
1. *Carry*: crop evidence per object = running average of ln p(score | object) / p(score | clear), steps by score and pixel height from the outside windows, object = half person, half other
   object (a thing the crop does not recognise must not be voted away). The average and not the sum, because far windows are strongly correlated (lag 5 about the same as lag 1: a steady view is one look). Memory 5, 10 or 20 frames.
2. *Better eye*: where the crop runs, whole-frame "nothing" evidence is limited to ln(1 - whole-frame detection rate at that size), and the larger of the two camera sums counts, not their total (same pixels, same network).
3. *Credit to another echo*: hold / count as nothing seen / half.
4.-6. reserve: person label from the carried evidence; hysteresis on the alarm (only if 1-3 leave steadiness under 80 %); repair of whatever 1-3 broke.

**At the end, once:** replay of the ride, report only: alarm share 400-700 m, first steady alarm, switch 2 false-alarm frames, wrong person rows, tripod.
Known limits: pasted persons on one ride's background; stress versions repeat the same scenes, so there are 4 + 6 independent person echoes, not 100.
