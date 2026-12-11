# v26 part B pre-registration (2026-12-11): separate blobs, steadiness, three evidence terms, blob objects without radar

Written and hash-frozen before any blob-stage number. Geometry model = A2 as chosen and checked under amendment 3 (passed on CHECK: damage p90 2 / 8 / 12 cm, curves R >= 500 m 1 / 3 / 8 cm).
v25 is the reference. `evaluate.py` is not read or run. Ride frames with the persons, the tripod and the ride's switches are report-only.

**Seen before this freeze (stated openly):** (a) the new expected rail with blobs on ride 630-775 and scenes H / C (8 frames); (b) the rail probability on the objects of the DEV scenes C, D, H by distance:
the network's rail mask is painted over the block, the tripod and the branch at every distance (probability 0.97-1.00), dips at the beam (0.8 at 70-200 m, a hole only near by), and is clearly low on drum and barrier; the stored maps are graded (0-255), not binary;
(c) mask outlines of 6 frames of each RailGoerl24 object recording, used to pick the recordings and to write the by-eye boxes; (d) the main conversation's error look (runs/night/LOOK.md). No blob output on any RailGoerl24 or CHECK frame was seen.

## Sets (labels fixed now: `eval/labels/v26_rg_objects.json`, `eval/labels/v26_partB_sets.json`)
| | DEV | CHECK |
|---|---|---|
| object approaches, synthetic | scenes C, D, H: block, tripod, barrier, drum, pole, beam, branch (all frames with the object 15-200 m ahead) | scenes G, I: drum, barrier, block, box, rock (persons and child reported) |
| real low / non-person objects (RailGoerl24) | recordings 11 (branch, boxes on the rail), 13 (bicycle), 46 (person lying along): 32 frames | 12 (wheelchair, bicycle), 14 (ladder), 48 (person lying across): 39 frames |
| persons on our track (RailGoerl24) | 49 frames of 13 recordings | 42 frames of 12 other recordings |
| clear track, switches and parallel tracks (RailGoerl24) | 63 frames (S 27, P 33, T 3) + 22 switch frames of recordings 11, 13 | 62 frames (S 20, P 35, T 7) + 11 switch frames of 12, 14 + OSDaR23 sequences 14, 18 (T and S labels) |
| clear track, ride | i = 101 + 12 k (20 frames), each also with a synthetic blade (seed 301) | i = 104 + 12 k (20 frames), each also with a synthetic blade (seed 303) |
Limits: recordings 11-14 are one place, as are 46 / 48; other recordings, same yard. RailGoerl24 has a wide lens: 40 m there has the pixel size of 200 m in our camera; "equivalent distance" = same pixel size in our camera. Single images there: no history, so steadiness is tested on the scenes and the ride only.

## Definitions
* An object is **found** in a frame if a blob (not 'mask ends', not 'behind nearer body') has its foot row within 3 px (RailGoerl24) or 9 px (scenes; horizon jitter) + 6 % of (row - horizon) of the labelled foot, overlaps it across the track (0.2 m slack) and scores at least the threshold.
* A **false blob** is a blob above the threshold that matches no labelled box (any box of the data set counts as explanation). Counted per 100 frames. Judged range: band at least 30 px wide, at most 200 m. `y_min` of the label file hides far parts where a labelled object is too small to box.
* **v25's blobs** on the same frames: the components v25 gives to its cues (non-background labels or person labels, foot within 1.6 m of its track centre, height 0.25-2 x a 1.7 m person), same match and judged range. v25 has one operating point.
* **Equal false blobs:** v26's score threshold is the lowest value whose DEV false-blob rate (clear + switch + ride + blade frames pooled) is not above v25's, or 2 per 100 frames if v25 is below that. Kept for CHECK.
* **Steady** (scenes, ride): the same place on the line (odometer) in at least 8 of the last 10 frames. First steady distance = distance when that first holds. A **camera-only object** = a steady blob.
* **Blob score:** set on DEV (candidates: hidden silhouette area in m2, depth of the probability dip, share of the band, rows). The per-frame blob evidence = log (share of object frames / share of clear frames) per score step, add-one smoothed, not decreasing in the score.
* **Evidence:** radar term as in v25; identity term = v25's body evidence (person / thing); blob term = blob evidence. Body and hole at the same place count once: the larger of the two. No blob never lowers a score; steadiness can only add (step fitted on DEV: steady against not steady).

## Iterations
At most 8 on DEV, one change each, about 10 minutes, all logged in `eval/out/v26_partB_iterations.md`. Planned: B0 as drawn; B1 pieces on one body are one object; B2 probability dip instead of the 0.5 mask; B3 'mask ends' against the track seen earlier at that place (barrier); B4 score; B5 steadiness; B6 blob objects without radar.
Accept if the DEV found share of low / non-person objects rises, or false blobs fall, without the other getting worse by more than 3 points.

## CHECK: once, with the state after the last iteration. Pass marks
1. Low / non-person objects, found share (mean over objects of the share of frames, scenes and real ones): v26 at least 10 points above v25, at false blobs per 100 clear / switch frames not above v25's + 2.
2. First steady distance on the CHECK scene objects (drum, barrier, block, box, rock): for v26's evidence (v25's bodies and blobs together) not nearer than v25's bodies for any object (10 m slack), and at least 20 m farther for two of the five.
3. Persons on our track (RailGoerl24): found share of bodies and blobs together not below v25's bodies - 0 points (by construction), blobs alone reported.
4. Switch, parallel and blade frames on their own: v26 false blobs per 100 frames not above v25's + 3.
5. Camera-only blob objects: no false one on the clear ride stretch 60-340 and on scenes G, I away from their objects (30 m), real ride switch 1 counted separately.
Not passed = reported as failed, per mark. Holes: share of frames with any hole per object and distance band, for the 0.5 mask and for the probability map, reported for all.

## After a pass
Wiring in `solution_v26` behind switches (all off = byte-identical to v25: full ride and one scene, CSV hash), then scenes A-J and the ride, report-only, with v25's stored crop scores. The 83-package suite only after a slot from the main conversation.
