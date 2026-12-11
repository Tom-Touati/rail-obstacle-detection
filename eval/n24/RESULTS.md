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
