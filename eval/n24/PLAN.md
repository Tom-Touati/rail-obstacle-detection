# N24 "standing or flat?": frozen plan (one page, written before any test scoring)

**Question.** Two frames, older one 15 / 30 / 50 % farther away. Warp the older one as if all were the flat track bed. Does a place disagree with
"flat" and agree with "standing here"? No radar, no colour; the rail mask is used only for the track line on the outside footage.

**Method (frozen code: core.py, run.py, ana*.py, final.py, numbers in frozen.json).**
1. Line-up: start from travel + horizon (ride) or neighbour-to-neighbour ground homographies (RailGoerl24, no odometry). Refine on the track bed only,
   nearest stretch first, then outwards: coarse shift search, then affine registration (ECC), second round without blocks that do not fit.
   The pair is thrown away when the median local correlation of the bed is below 0.45 or the correction is larger than 50 %. Never scored then. Where two neighbouring frames cannot be linked (recording 57, fast parts) a new stretch starts.
2. Score: 7 patches per place, 0.45 m high (1.1 m wide between the rails, 1.7 m wide over both rails, five 0.6 m wide side by side). Thin tall patches were tried and dropped. For each: (a) how much better "standing"
   explains the older frame than "flat", (b) how much worse "flat" fits here than elsewhere in the same frame. Mean over all pairs (at least 3), put on a
   scale from clear development ground, both clipped, averaged, then averaged over the distance bands passed so far. Place score = strongest patch.
3. Bands: ride 170-105, 105-60, 60-32 m; RailGoerl24 28-16, 16-9, 9-5 m (wide lens, about the same pixel sizes). **Deciding level: first two bands (by 60 m / by 9 m).**
   The other two levels are reported, not used to decide.

**Development data (seen; 5 tries in all: line-up, patch set, score, anchored track line, thin patches dropped):** RailGoerl24 recordings 11 (two boxes on the rails), 46 (person lying along), 55 (clear);
ride places 430-800 m with scenes C, F, H, I. Result there: 3 of 3 real (the person only just; 2 of 3 at the frozen line, which also has the switch yard in it), 9 of 12 pasted at the deciding level.
Missed there: tripod, pole, one person.

**Test 1, the decider: real footage.** RailGoerl24 recordings 12, 13, 14, 43, 47, 48, 54, 57, 59. Eight objects standing or lying on the track: bicycle,
wheelchair (12), bicycle lying, ladder standing (13), ladder lying (14), person lying (43, 48), closed gate (57). Report only: stroller beside the left
rail (12), person beside the track (47). Positions: labels or marked by eye before scoring. Recording 44 has no visible object and is left out.
Clear places: plain track of the same recordings, without +-objects, the ground hidden behind them, and people walking there. Switch parts marked by
eye, listed separately. An object counts as found if the strongest score within 1 m is above the line that 1 % of clear places pass (best score within 1 m too).
**Test 2: pasted** grey block, rock, branch, tripod at 226, 322, 412, 860 m of our ride (16 cases), foot on the ballast plane, carried from frame to frame by
lining up the stones around it. Clear places: the untouched ride at 195-430 and 800-915 m. Window 5 m.

**Pass rule.** Real: at least 5 of 8 found at 1 false per 100 clear places, and at least 6 of 8 could be scored (ground lined up). Pasted: at least 8 of 16.
And the frozen development line must let through at most 3 % of the clear test places. Fewer than 6 real cases scored: "promising, not proven".
**Also reported:** share of pairs lined up, switches, distance error, ms per frame, ride persons / tripod / switches (report only).
**Known limits before the test:** the same yard (other places, other days not guaranteed) for development and test; the hour-6 try had looked at recordings 43, 46, 48
with another method; the object pictures of the test recordings were seen when their positions were marked, scores were not; few independent clear places.
