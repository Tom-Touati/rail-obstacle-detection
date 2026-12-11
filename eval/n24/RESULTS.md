# N24 "standing or flat?": result (2026-12-11)

Plan frozen before scoring: `PLAN.md`, SHA-256 b819a4756f35...; all file hashes in `FROZEN.sha256`. Picture: `eval/out/n24_grid.png`. Not wired into any solution.

| | found at 1 false per 100 clear places | found at the line set beforehand | what that line lets through |
|---|---|---|---|
| **Real objects, RailGoerl24, by 9 m** (wide lens, like about 55 m for our camera) | **6 of 8** | 5 of 8 | 0.7 % of clear places, 1.1 % of switch places |
| Pasted on our ride, by 60 m | **15 of 16** | 16 of 16 | 3.4 % of clear places: one spot, a loose rail end |
| Earlier, by 16 m / 105 m | 1 of 8 / 5 of 16 | 2 of 8 / 13 of 16 | 1.7 % / 10.3 % |
| Later, by 5 m / 32 m | 6 of 7 (gate not scored) / 16 of 16 | 5 of 7 / 16 of 16 | 0 % / 0 % |

- **Verdict: the real-footage test passes its frozen rule** (at least 5 of 8 found, all 8 could be scored, line at most 3 %). Pasted: count passes, the 3 % limit is missed by 0.4 points.
- Real, found: wheelchair, bicycle, bicycle lying (exactly on the line, missed at the line set beforehand), ladder lying, person lying across, closed gate. Missed: ladder standing (thin legs), person
  lying along the track (low and long, nearly flat; found only by 5 m). 7 of the 8 are painted over as rail by the segmenter.
- Report only: stroller at the left rail found, person beside the track not.
- **Line-up works now:** our ride 92-97 % of the frame pairs, RailGoerl24 test 84 % at 9-16 m, 72 % at 16-28 m (was 6 of 25). Worst: recording 57, fast, one picture per 1.2 s: 60 of its 382 frame steps could not be linked.
- **Switches:** outside switch parts pass 2.2 % at the 1 % line. On our ride the switch at 970-1075 m stays flat (1.1), the loose rail end at 824 m is called standing (2.65). It does stand up.
- Shadow across the track at 1078-1096 m: flat (0.4). Ride persons / tripod (report only): farther person 3.9, nearer person 1.5 (missed), real tripod 4.0 at 170-105 m, but the two persons stand in front of it.
- **Distance:** the strongest place is too far: median +1.5 m at 9-16 m (real), +8.5 m at 60-105 m and +3 m at 32-60 m (pasted). The first place over the line is nearer the truth (median 0 m real, -2 m pasted by 32 m).
- **Time:** 224 ms per frame (median, p95 252) on one CPU core, plain Python: line-up 102, score 118, places every 2 m. Offline runs cost more (nine pairs per frame). Too slow as is.

## Faults and limits
1. The scoring code took 1197-1205 m of the ride as clear, the ground behind the real persons and just in front of the real tripod. The plan says 195-430 and 800-915 m. With the code as frozen the pasted
   count by 60 m is 0 of 16; the table uses the range written in the plan (`where.py` prints both).
2. Seen only afterwards: 785-832 m of the planned "clear" range is a switch. Without it (hindsight) the line set beforehand lets nothing through and 16 of 16 are found.
3. Few independent clear places: about 228 real, 35 on our ride. One yard for all real cases; only two lying persons on the track.
4. The 1 % line of the first column comes from the test's own clear places, as the plan says; a live system has only the line set beforehand.
5. A standing or very slow train learns nothing. Ground beside the rails lies lower than the track and gives the strongest false place (2.4, inside of a curve).
6. After freezing, one line in `run.py` was added: skip frames without an image (the pasted sets have gaps). No scoring change. Paths in `data.py` were made generic before any score was seen.

## Fast version (07:45, after the test; a regression check on used material, not a new test)
Code: `fast.py` (line-up and score), `live.py` (time per frame), `regress.py` (old against fast), `regression_fast.txt`, `lines_fast.json`.

| one core, as it would run live | median | p95 | longest |
|---|---|---|---|
| CPU server (Xeon 8488C), frames 100-299 | **11.1 ms** | 12.1 | 13.2 |
| desktop PC, frames 0-599 | 29.0 ms | 34.2 | 59.7 |

- The old version needs 22 ms per frame pair on the server, the fast one 3.7 (desktop about 73 against 10). Reading the picture file is not counted.
- What was done: keep only the track strip; line each band up at the resolution where a pixel is about 3-4 cm; cut all seven patches from one straightened patch;
  places every 2 m instead of 1 m; nearer beds only when the direct line-up fails; a new set of nine pairs only every 5.6 m of travel, at most three pairs per frame. (The test also used one set per 5.6 m.)
- The numbers shift a little, so scale and lines were derived again from the same development runs by the same rule. Fixed lines at the deciding level: real 1.82 -> 1.84, ride 2.30 -> 2.04.

| deciding level | old | fast | different verdicts |
|---|---|---|---|
| real, fixed line | 5 of 8 | 5 of 8 | none |
| real, 1 false per 100 | 6 of 8 | 6 of 8 | none |
| pasted, fixed line | 16 of 16 | 16 of 16 | none |
| pasted, 1 false per 100 | 15 of 16 | 13 of 16 | lost block, branch, tripod at 412 m; gained tripod at 322 m |

- The three lost ones score 2.25-2.45 (old 2.84-3.04) and fall below the loose rail end of the switch at 785-832 m, which sets that line (2.47). Finer patches, finer resolution and places every metre did not bring them back; cause not found.
- On the ride the fixed line now lets 9.1 % of the planned clear places through instead of 3.4 %, all on that same switch; the highest score on track without a switch was 1.35 (old 1.14), the weakest pasted object 2.25.
- Other levels: late real +standing ladder, +gate, -person lying along; early 1 to 3 changes; by 32 m one pasted object less at the fixed line (15 of 16). Scores of old and fast agree well (correlation 0.93 over 1,769 outside places, five-shift variant).
- Line-up got no worse: ride 93-100 % of pairs (old 92-97), outside test 92 % at 9-16 m and 78 % at 16-28 m (old 84 and 72).
- The strongest place reads farther: +2.4 m real (old +1.5), +10 m pasted (old +8).
