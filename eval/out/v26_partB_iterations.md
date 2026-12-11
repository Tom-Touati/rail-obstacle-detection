# v26 part B, iteration log (rules: v26_partB.md, v26_partB_amendment1.md)

DEV only. Found = mean over the low / non-person objects (scenes C, D, H and real ones) of the share of frames; false = false blobs per 100 clear frames (125 frames: clear, switch, parallel track, blades).
v25's own bodies on the same frames: found 0.23, false 0.0 (distance 15-200 m).

| it | change | result on DEV | kept |
|---|---|---|---|
| B0 | as drawn: 0.5 mask, one blob per foot | every blob: found 0.41, false 30.4, nearly all thin slivers along the band edge | start |
| B1 | a piece at the edge is dropped if a whole track is visible beside it; score = silhouette at least 0.15 m inside the edge | slivers score below 0.06; large false ones left only in one recording with very tight yard curves (R about 100 m) | yes |
| B2 | pieces that join right above the ground, or lie on one body, are one object | same counts; bicycle and lying person no longer cut in two | yes |
| B3 | a tight curve is allowed when the rail shows it very clearly; uncertainty grows only beyond the last rail seen | false 4.8 to 1.6 at the same score, on switch frames 8.9 to 0; geometry tests unchanged (D 3 / 9 / 13 cm, C 1 / 3 / 11 cm) | yes |
| B4 | probability dip (0.8) instead of the 0.5 mask; score x clearness, less for long thin slivers | beam: never steady to steady from 133 m; found 0.38 at false 1.6 (0.9 as limit was worse) | yes |
| B5 | a rail end that stays at one place on the ground is an object, not the end of the mask | barrier at 100-150 m: 0.48 to 1.00; found 0.40, both together 0.42 | yes |
| B6 | amendment 1: region to 200 m (R), to 350 m (R+), 12 cm doubt strip (S), both; at most 1 false per 100 | R 0.34, R+ 0.23, S 0.22 with the same rule for the mask end (0 settings passed without it), R+ with S 0.28 (objects counted from 28 to 350 m). S sees drum and beam farther in our camera (drum 179 against 149 m), but fails on thin real objects | R |
| B7 | evidence per score step (`solution_v26/blob_llr.json`), steadiness step +0.73; image alignment of v25 lowers the spread of the foot distance from 3.0-3.8 % to 2.0-3.4 % | used in the wiring, adds only | yes |
| B8 | a blob seen in 8 of 10 frames at one place is an object without radar (at most 60 %) | alarms: beam never to 119 m, barrier 76 to 123 m; no other new alarm in C, D, H. Place = median of 20 sightings | yes |

Correction to the interim message: "drum 149 against 137 m, barrier 158 against 128 m" counted both systems only from 200 m on. Counted from 350 m, v25's bodies see the barrier steadily from 236 m and the drum from 218 m, farther than the blob. The blob's gain is the beam, the small real objects and nearer distances, not those two.

After CHECK: B6 counted false blobs on outside pictures only to 39 m (200 m times the lens ratio); the part B definition goes to 52 m, where the chosen limit 0.024 gives 4.0 false per 100 on DEV. The limit was therefore set too low; CHECK was scored with it as frozen.
