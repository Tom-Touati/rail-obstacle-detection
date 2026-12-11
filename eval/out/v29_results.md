# v29 = v16 + blob objects without radar (2026-12-11): 4 of 5 marks met, NOT passed (false-alarm time)

**Read "After the review" at the end first: the suite gain is in-sample for the blob, and one explanation below was wrong.**

Frozen plan `v29_plan.md`; 83 packages, once, stored masks, far crop off, code unchanged from v26d. Tables: `v29_suite.txt` (`eval/v29_table.py`).

| mark | v16 | v29 | |
|---|---|---|---|
| 1 hazards alarmed, of 289 (at least +10) | 178 | **209** | met |
| 2 seconds under false alarm (at most +10 %, 362 s) | 328.8 | **422.0 (+28 %)** | **failed** |
| 3 a person alarmed later than with v16 | | none; no hazard of any kind later or lost | met |
| 4 ride: frames with a false alarm on no hazard (at most 1) / wrong 'person' rows (0) | 0 / 0 | 1 / 0 | met |
| 5 off = v16 (ride, scene G night), causality (4 cuts) | | identical, passed | met |

v16's own rows are unchanged in all 83 packages. Cost: 26.1 to 40.9 ms per frame on one idle core (+14.8 ms).

## The main risk did not show
Night, fog, dusk, compression, noise and wrong exposure made **no false hole anywhere**. The new rows with nothing near them (21.8 s in 83 packages) are the cover of the switch motor at switch 2 (19.4 s, in 10 of the 19 ride packages, most in rain, dirt and roll) and a child in motion blur placed 29 m off (2 s).
The cover is a real thing between the rails, but no obstacle.

| type | packages | hazards | alarmed v16 | v29 | false alarm s v16 | v29 |
|---|---|---|---|---|---|---|
| clean | 11 | 33 | 21 | 25 | 60.6 | 78.2 |
| night | 6 | 22 | 11 | 14 | 13.6 | 15.4 |
| dusk | 6 | 22 | 14 | 17 | 25.8 | 29.0 |
| fog | 6 | 22 | 12 | 14 | 6.8 | 16.2 |
| glare | 6 | 22 | 15 | 17 | 40.4 | 44.8 |
| rain | 4 | 16 | 12 | 12 | 27.6 | 34.2 |
| overcast | 4 | 16 | 12 | 12 | 16.8 | 19.8 |
| underexposed | 3 | 9 | 4 | 7 | 0 | 6.2 |
| overexposed | 3 | 9 | 5 | 7 | 0 | 2.0 |
| strong compression (jpeg20) | 3 | 9 | 4 | 5 | 0 | 0.4 |
| blur + compression | 4 | 16 | 13 | 13 | 0 | 2.8 |
| low resolution | 3 | 9 | 5 | 7 | 0 | 4.4 |
| noise | 3 | 9 | 4 | 6 | 0 | 1.2 |
| dirty lens | 3 | 9 | 4 | 7 | 0 | 8.4 |
| motion blur | 3 | 9 | 3 | 5 | 0 | 3.0 |
| shake | 3 | 9 | 5 | 7 | 13.6 | 15.6 |
| pitch | 4 | 16 | 12 | 12 | 43.6 | 46.8 |
| roll | 4 | 16 | 11 | 11 | 33.2 | 43.4 |
| yaw | 4 | 16 | 11 | 11 | 46.8 | 50.2 |

## What the 93 s more are (24 pictures looked at, `eval/v29_look.py`)
* **Right object, wrong distance: 49 s.** 36 s of it only because the pasted objects stand on the wrong plane (4 % too far for the camera, a fault of the scenes). Without that fault about 59 s more would remain, +18 %: the mark fails either way.
* **Nothing there: 22 s**, see above.
* ~~The rest, about 22 s: a second row at a spot v16 already reports.~~ Wrong, see "After the review", point 3.
* Switch 1's motor cover appears too (4 s, scene I, counted above as a wrong distance to the child behind it).

## What is gained
31 more alarms: beam (H in 12 packages, J), box (I in 13), pole (J), child (2) and the second person behind another (G, 2). In bad pictures late: beam at 30-50 m in night, fog, noise, dirt, low resolution, shake; box at 73-120 m. Barriers are alarmed 23-30 m earlier in 7 packages.
Most of the 31 are the same two pasted objects under different weather: about 6 different objects, not 31.

Never found: grey blocks, tripod, branch, rock. Hanging objects (gate) are placed 5-8 m too far (known from v26d).

## For the decision
Every gain comes without touching a row of v16, and the price is wrong distances and double rows rather than phantoms. The frozen limit for false-alarm time is missed, so this is not a passed replacement for v16. `solution/` and `results.csv` are untouched.

## After the review (2026-12-11, documentation only, code unchanged)
Verdict of the independent review: **not fit to replace the submission.** The code is safe and no crash was found. What has to be read differently:

1. **The suite gain is in-sample for the blob.** All 31 new alarms come from scenes G, H, I, J and their stressed copies, and the rules of v26d were set on scenes C-J. The only held-out evidence is v26d's six new scenes: 6 of 6 objects alarmed, one of four marks failed.
2. **The 19 ride packages gain no alarm at all.** They only get 19.4 s of false alarm, the cover of a switch motor.
3. **The false-alarm accounting was explained wrongly.** `own_eval.py` does not count a second row that lies within 5 m or 3 % of a hazard. The added time is, recounted: 70 s of rows at a wrong place or with nothing there, and 26 s of rows still shown just after the object was passed. Second rows within the rule
   (another 12 s) are **not** in the 93 s, so the cost of duplicates is understated: in scene E 49 blob rows stand beside radar row r27 and only 24 were counted. "Right object, wrong distance" in this file accepts up to 15 m or 10 %, which is generous.
4. **Risks never tested.** Anything that replaces the rail on the ground alarms steadily: a made-up 4 m level crossing (by the reviewer) gave an alarm from 118 m to 3 m at 60 %. Blob rows also ignore the map of known structures.
5. **Open code points for a later version** (nothing was changed):
   * blob rows must only take free places of the 10 rows: with 12 radar tracks a blob pushed out radar rows (`perception.py:202-206`);
   * the switch is silent and the solution hash is the same switched on and off (`perception.py:27`), so a result file does not show which one ran;
   * `anchor.json` and `blob_llr.json` are prepared files that no report describes (source: ride frames 0-449 and the DEV set);
   * the ids of blob objects are not stable when a hole is lost and comes back;
   * the per-package summaries of the suite are not in the repository, only the table `v29_suite.txt`.
