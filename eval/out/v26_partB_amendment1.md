# v26 part B, amendment 1 (2026-12-11): one more DEV iteration, the "doubt map" strip (idea N13) against the region dip

Written and hash-frozen before any score of the strip on the v26 DEV set. Asked for by the main conversation. Source: idea N13 (runs/night/NIGHT.md, hour 2): average 1 - rail score over a 12 cm high strip at the foot,
at a fixed place on the line, over past frames. Its authors set their line on scenes C, D, H, I, J, so it is a hint, not a result.

**Seen before this freeze:** the N13 picture (doubt by place and frame in scenes C, D, H, **I** and J). Scene I is a CHECK scene of part B: I have therefore seen that its box (and its child) leaves a trace in the rail score.
No v26 output on scene I was seen, and nothing is set on it. Scene G and the RailGoerl24 CHECK recordings are unseen. The CHECK report will give scene I apart from G as well.

## Candidates (same anchored track, same DEV frames)
* **R** region dip as after iteration B5 (pieces below 0.8 probability, at least 3 rows), judged to 200 m.
* **R+** the same, judged to 350 m (band at least 20 px wide), everything else equal.
* **S** strip: at every metre of the line, doubt = 1 - mean rail probability in the strip 0-12 cm above the ground, within 0.5 m of the centre of the anchored track (at least 1 image row); mean over the last 10 frames at the same odometer place (at least 5 seen). A detection is the near edge of a stretch whose
  mean doubt is above the line; its foot is that place. Judged to 350 m, only where the lateral uncertainty is below 0.6 m. Single pictures (RailGoerl24): no averaging.
* **R u S** either of the two, both lines raised together (each candidate's line at the same number of false detections).

## Scoring
* Scenes C, D, H now counted from 28 m (foot visible) to 350 m; the real object frames as before. "Found", false blobs and steadiness as in part B; a detection beyond 200 m uses the same row tolerance.
* Equal false blobs: at most **1 per 100 clear frames** (125 pooled clear / switch / ride / blade frames: at most 1) **and** at most 1 per 100 on the clear ride stretch 60-340 (281 frames). v25 has 0.
* Deciding number: mean found share over the DEV low / non-person objects. A candidate replaces R if it is better by at least 3 points; the simplest within 3 points of the best is kept (order R, R+, S, R u S).
* Also reported: first steady distance per object. This uses one of the remaining iterations (B6); evidence terms and blob objects without radar follow as B7 and B8. CHECK stays once, at the end, with the part B marks (distances there counted to the same limit as the kept candidate, for v25 too).
