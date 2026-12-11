# N27 (the camera keeps its own list of bodies): results

Plan and pass marks: `n27_plan.md` (frozen first). Picture: `runs/night/n27_grid.png`. Code: `solution_n27/` = `solution_v25/` + N9 + `bodies.py`, switch `N27_BODY` (0 = v25 + N9: the rows are byte-identical on
scene A, scene G and the ride). `evaluate.py` was not read or run.

## 1. Result: FAIL on all three frozen marks (CHECK was run once)
CHECK = scenes B, J, G + a person on a switch (SA, SG, SF, SI), the last four also with a map entry there.

| | v25 + N9 | N27 | change | mark |
|---|---|---|---|---|
| false-alarm seconds on empty echoes | 462.2 | 380.4 | -18 % | at least -33 %: **missed** |
| alarm seconds on true hazards | 981.4 | 858.8 | -12.5 % | at most -3 %: **missed** |
| persons with the first steady alarm more than 50 m later | | 11 (5 in B, J, G; the same 3 in both switch sets) | | 0: **missed** |
| alarm seconds on true hazards inside 200 m | 361.8 | 374.8 | +3.6 % | beside |
| wrong person rows | 2204 | 1645 | -25 % | beside |
| camera's own alarm at no true object, s | 19.0 | 19.0 | 0 | beside |
| camera's own caution rows, s | 0 | 53.8 | | beside |

By part (false seconds / true alarm seconds): scenes B, J, G 49.8 -> 16.8 / 239 -> 181; person on a switch 206.2 -> 181.8 / 385 -> 349; the same with the map entry 206.2 -> 181.8 / 358 -> 329.
DEV (A, F, I): false 70.6 -> 38.2 (scene A's empty echo 39.4 -> 14.2), true 285.4 -> 299.0, one person (P2 in A) later. DEV looked much better than CHECK.

## 2. Why
* The idea works where body and empty echo are far apart: switch 2 in B 20.8 -> 5.6 s, in J 23.6 -> 7.0 s. It does not where an empty echo stands 30 m behind the person (the switch cases, 170.6 -> 154.2 s): the
  remembered place is good to about 15-25 % at 200-700 m, 5-9 % inside 200 m, so 30 m cannot be told apart.
* Most of the lost true alarm was borrowed too. After the score, every alarm second was split by whose body earned it (`eval/n27/earned.py`, CHECK): own body 483 -> 523 s, somebody else's body 484 -> 322 s. This explains the
  second mark; it does not change it. An obstacle that was alarmed by luck is not alarmed any more and nothing replaces that.
* One loss is real and serious: scene G, the person behind a pair. The three were one blob earlier; he inherits the place of the pair and has no alarm in 21 frames (4.2 s) inside 200 m, before in none.
* Not solved: person P2 in A, of whom only the upper body shows. He looks like a whole person at twice the distance (place error about +100 %); switch 2 in A stays at 20.4 s.

## 3. A person standing on the switch
His alarm is kept in all eight cases. Alarm seconds without / with a map entry: A 28.2 -> 41.2 / 23.2 -> 36.0, G 46.2 -> 51.6 / 41.6 -> 45.8, F 59.2 -> 59.6 / 49.8 -> 55.2, I (child) 11.0 -> 14.8 / 3.2 -> 10.0. First steady
alarm of these persons: never later, up to 392 m earlier (child with map entry 88 -> 480 m). N10's cases (invented echoes on the persons of B and J) were NOT run: their crop maps are not in v25's cache.

## 4. The ride (report only)
| | v25 | v25 + N9 | N27 |
|---|---|---|---|
| switch 2 false alarm, s | 3.6 | 1.0 | 2.4 |
| wrong person rows | 35 | 46 | 42 |
| first steady alarm near / far, m | 686 / 657 | 686 / 677 | 686 / 677 |
| alarm share 400-700 m near / far, % | | 40.2 / 30.2 | 49.2 / 38.5 |
| tripod alarm, s | 31.2 | 35.8 | 37.2 |

(v25's first alarms and tripod from `n1_results.md`.)

## 5. What was built, and what to know before trusting it
* Place per body: a grid over place, one constant row error and the person's height; each frame may show only a piece of the body; old looks fade. The horizon is steadied with the image alignment of the far crop.
* One body counts for one echo. An echo further than the limit from the remembered place gets no credit.
* Addition that goes beyond pure credit: an echo keeps the fading credit of ITS OWN remembered body for up to 2 s while the body is missed (`N27_HOLD`). On DEV it gives 252.6 -> 299.0 s of true alarm at equal false alarms.
  Without it N27 would miss mark 2 on DEV as well.
* Five scored iterations on DEV, as planned. Between them about 12 settings of the place estimate were compared on DEV by place error only (`eval/n27/tune.py`), not by alarms.
* SA, SF and SI use the DEV scenes A, F, I with other radar tracks, so this part of CHECK is not fully new. Crop maps of added echoes are cut from the nearest stored one.
* Time was not measured; the second image alignment is shared with the far crop, the body list adds CPU time on every frame.

## 6. Looked at
27 body tracks (7 views each, scenes A, F, I) before the final run and 20 (ride, G, B) after it. Whole persons are followed well from about 500 m. Seen faults: legs or vest alone start a second body that is placed too far
(scene A); two persons side by side become one body (ride, G); persons missing their lower part are placed at twice the distance; signs, poles and a signal lamp are followed too but are off the track.

## 7. Recommendation
Do not adopt N27 as it is. Worth keeping: "one body, one echo" and the hold of the own body. Before another try: a body that splits must start new lists for its parts (scene G), and true alarms should be counted by whose
body earned them, otherwise every correct credit rule fails mark 2. Both need new scenes: B, J and G are used up.
