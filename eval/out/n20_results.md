# N20: a small network for tiny people

Plan frozen first (`n20_plan.md`), changes `n20_amendments.md` (A1-A3), code and weights `eval/n20/`, tables `n20_dev_table.md`, `n20_check_table.md`, `n20_extra.txt`. `evaluate.py` was not read or run. The ride's persons, tripod and switches trained and chose nothing.

**In short.** A 2.9 M parameter network trained only on 8-25 px people finds **80 %** of real persons at 450-800 m where v25's crop score finds **50 %**, at 1 false in 1000 clear places. The mean of both finds **85 %**. On the ride the gain is much smaller: steady from 450 / 500 m instead of 408 / 433 m, and almost nothing beyond 500 m.

## Deciding number (CHECK, read once: 184 crops of 8 OSDaR23 persons and 12 RailGoerl24 clips, 2266 clear places)
| method | found | OSDaR23 | RailGoerl24 | minus v25, 95 % interval | rule (+10 and above 0) |
|---|---|---|---|---|---|
| v25 crop (N6's curve gives the same order) | 50 % | 15/40 | 77/144 | | |
| N2's DINOv2 | 53 % | 22/40 | 76/144 | +3 [-28, +21] | fail |
| N2's DINOv2 + v25, simple average | 70 % | 29/40 | 100/144 | +20 [-4, +31] | fail (interval) |
| **new network** | **80 %** | 26/40 | 121/144 | +30 [+1, +46] | pass, only just |
| **new network + v25, simple average** | **85 %** | 33/40 | 123/144 | +35 [+8, +47] | pass |

By distance (v25 / new / average): 450-550 m 59 / 78 / 84 %, 550-650 m 59 / 83 / 85 %, 650-800 m 34 / 79 / 85 %. At 1 in 100: 71 / 93 / 92 %.
Clear ride places alone (833, frames and places not used in training): v25 0, new 1, average 0, N2's DINOv2 1 at the common level; at a level set without the ride 0 / 1 / 0 / 9. The ride's own track with the far figures blanked: 0 of 311 for v25, new and average.

## Iterations (4 of 6, chosen on DEV)
| | parameters | DEV at 1 / 5 / 10 in 1000 | CHECK at 1 in 1000 (decided nothing) |
|---|---|---|---|
| 1 CNN from scratch | 1.0 M | 82 / 88 / 91 | 75 |
| 2 ResNet-18 without its last stage, ImageNet weights | 2.9 M | 84 / 91 / 93 | 73 |
| 3 DINOv2-small, last 4 blocks trained | 22 M | 87 / 92 / 96 | 87 |
| **4 = 2, taught by 3** | 2.9 M | 80 / 94 / 96 | **80** |

Even the network from scratch beats v25, so the training pictures seem to matter more than the model. The large one may be better still (87 %), but its interval is [-21, +50].

## Ride (report only)
Steady from (80 m of consecutive looks, at least 8 of 10 above the level, down to 300 m): nearer person v25 408 m, new 450, average 442; farther person 433, 500, 500. Between 500 and 800 m the new network is above the level in 8 of 72 looks, v25 in 0.
By eye both are visible there: a dim green vest over almost black legs that melt into the dark trees. The scores lie just below the level. The large gain on outside pictures does not carry over to this camera and scene.

## What fools it (56 CHECK, 56 DEV and 32 ride tiles opened)
- Missed, 24 of 37 opened: 8 very dark station scenes (3 not visible to the eye), 11 half hidden or melting into bushes, wagons or a bright post, 5 plain small figures.
- False on clear places: equipment beside a train front, a post with foliage; just below the level wagon parts and hedges. On DEV fence posts and tree trunks. v25 fires on white signal boards instead, so the two make different errors and the average helps.
- **Person-shaped empty pastes on the track: 14 of 100 fire (v25 4, average 9).** Pasted real objects on the track: 0 of 100. N2's shortcut (track in the middle = nothing) is not there: persons on the track are found and empty track stays quiet.
- v25's FAR CHECK persons at 450-800 m: v25 6, new 9, average 12 of 24; the pasted ones stay hard (0 / 3 / 4 of 14).
- Three aligned crops instead of one: no gain (26 of 40 both; 33 against 35 at 1 in 100).

## Cost
3.8 ms per call on the T4, for one or four places (v25's crop 32 ms); 34 ms on one CPU core. 5.7 MB of weights. GPU use about 1 hour, at most 4.7 GB.

## Limits
- CHECK is 20 independent persons or clips. RailGoerl24 TRAIN, DEV and CHECK are different tracks of one site with one camera and partly the same actors. OSDaR23 alone: 38 to 65 %, 8 persons.
- The level rests on the two or three highest of 2266 places from few scenes. It is not a field rate. The far backdrop of the ride is the same in TRAIN and CHECK.
- The "real objects" column of the tables is not a false alarm rate: N2's `board_a` stands beside real persons inside the search gate.
- Calibration: the network is too modest on CHECK (a stated 53 % was right in 78 %); Cllr 0.17.
- CHECK was built twice: the first file was cut off while being written, before any score.

## Recommendation
Try the average of the two log-odds as the far-crop person term, in place of v25's yes/no step, on the full ride and the scenes before anything depends on it. It does not fix the credit between echoes (N1 / N9), and it should not be expected to move the first ride alarm much. Next gain: outside pictures of people in dark trousers and dull vests in front of dark trees, chosen without the ride.

## Data and weights
| name | version | licence | use |
|---|---|---|---|
| RailGoerl24 | as in `eval/external` | CC0 | persons, track |
| OSDaR23 | 11 sequences, as in `eval/external` | images CC BY-SA 3.0 DE, labels CC0 | persons, track |
| COCO 2017 train | annotations zip SHA-256 113a836d..., 7,500 pictures | annotations CC BY 4.0; pictures only CC BY 2.0, CC BY-SA 2.0, no known restrictions, US government | persons, objects, backgrounds |
| ResNet-18 | torchvision IMAGENET1K_V1 (f37072fd) | BSD-3 | start of 2 and 4 |
| DINOv2-small | ed25f3a3 | Apache-2.0 | teacher, N2's baseline |

More OSDaR23 sequences were wanted, but the server's bot check refuses scripts and was not bypassed.
