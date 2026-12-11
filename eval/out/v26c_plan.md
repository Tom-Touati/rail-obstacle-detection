# v26c plan (2026-12-11), frozen before the CHECK variants are scored

**Correction first.** I reported that v26b's second row in scene F came from a person whose feet are hidden behind the barrier. That was wrong. Looked at frame by frame, the barrier hides nothing there: the horizon taken from the INS pitch moves by 9 rows
within 2 s, the blob is read 20 % too far for a few frames, leaves the 10 m gate around the radar row and is taken for a second object. The same happens on the real ride (report-only): blob rows 12-16 m in front of persons v25 already reports.

**Rule of v26c** (`solution_v26/railblob.py: claim`, switch `V26_CLAIM`, 0 = v26b). In the image a body and the hole under it have the same foot, whatever the horizon does. So: a blob that lies on the body v25 credited to an object that already raises an alarm is that object. If v25 has no body for it, the nearest
blob within the old gate is taken, one per object. Every other blob stays free, also within 10 m of a reported object: v26b would have swallowed it. Only the body whose foot fits the radar distance best counts (v25 credits every left-over blob near the object, also a second person).

**Material:** 12 variants, 34 frames each, pasted into ride frames with the scene tools, objects on the **ballast** plane (no 4 % fault), segmented with the same model on the CPU (largest difference to the GPU run 5 of 255 on one frame). One object in front, 10 with a second one 2-15 m behind, 2 alone, feet visible or hidden, `eval/v26c_variants.py`.
DEV D1-D6, CHECK C1-C6 (fixed before anything was run). DEV also: scenes C-J, already seen. On DEV: rows too many 0 for v26b and v26c; both visible objects reported 31 and 36 frames; scenes: second rows on one object 4.4 to 2.2 s (scene F's is gone), no gain of v26b lost.
D6 is mislabelled: at 90-140 m the beam does hide the feet of the person 6 m behind. Known weakness (D5): with one radar echo and two people side by side the echo can change from one to the other; the number of rows stays right.

**CHECK, once, C1-C6. Marks:**
1. *Rows too many* (alarm rows within -12 to +30 m of the front object, more than the objects that can be told apart or that v25 reports itself): at most 2 in 204 frames and not more than v26b.
2. *Second objects with visible feet* (C2, C4, C6): frames in which both are reported not fewer than with v26b.
3. Place error of blob objects above 100 m: 90 % under 12 m.
4. Scenes C-J: no steady alarm distance of v26b lost (2 m slack), no new false place; switched off byte-identical to v25.
The variants show few duplicates with v26b on DEV, so mark 1 may not separate the two; the ride (report-only) shows the case itself.
