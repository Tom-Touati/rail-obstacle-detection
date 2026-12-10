# N6 and N7: plan (frozen before any score is computed)

**Question.** N6: can the strength of the far-crop answer replace v25's yes/no step (full evidence above 0.003) at 1 false answer in 1000 clear places? N7: does a larger (x8) or contrast-stretched crop find more persons at 450-800 m?
Score everywhere = v25's: person probability averaged over a person-sized box, best place inside v25's own gate. Code: `eval/n6/`, seed 67. One frame unless stated.

**Data** (DEV and CHECK never share an OSDaR23 sequence, a RailGoerl24 location or a half of the ride)
| set | DEV / CHECK | what |
|---|---|---|
| far | 225 / 225 | v25's FAR set: 60 persons (5 real video + 7 pasted per range bin), 150 clear places, 15 drawn objects per half. Already seen by v25 and by the author of the idea at 0.05: only the variants are new |
| fresh | 1000 / 1000 | NEW clear places, 250-800 m: 500 ride, 250 OSDaR23, 250 RailGoerl24. Ride: beside the track, whole ride, first / second half. Every labelled person, the tripod and both switches are projected at ANY distance; a place whose search region touches one is dropped. Video: no annotated person, vehicle or animal in the region |
| dark | 16 + 13 / 30 + 27 (450-800 m + 250-450 m) | persons of RailGoerl24 in front of dark vegetation: surroundings at least 50 % vegetation and median grey at most 90 at native size, person visible from head to foot there, whole picture shrunk (at most 8 x), at most 6 per clip. Split by even / odd clip number: nearly all stand at one location, so DEV and CHECK share scenery |
| real | 68 / 32 | every visible upright OSDaR23 person, shrunk to 300, 450, 600, 750 m. Overlaps with the video persons of `far` |
| ride | 146, report only | the ride's two persons, 900 to 300 m, one frame per 8 m. Chooses nothing |

**N7.** Crops: x4 (v25), x8, each plain, percentile stretch (1-99 % of the part below the skyline to 16-240, gain at most 4) or CLAHE (4 x 4 tiles, clip 3), fitted on that crop only. x8 sees +-24 px, enough for the gate only from 450 m, so "x8" = x8 from 450 m, x4 with the same contrast below.
- Number: persons of `far` at 450-800 m (24 per half) with score above 0.05. Picked on DEV: the most persons among variants with at most 1 of 150 clear places above 0.05; ties go to x4, x8, x4p, x8p, x4c, x8c in that order.
- **Pass: picked variant at least +4 persons on DEV and +3 on CHECK against x4, with at most 1 of 150 clear places in each half.** CHECK is read once, for x4 and the picked variant only.
- Reported beside it: real video persons, the dark subset, drawn objects. At most 6 changes after the first DEV table, each logged here; none is planned.

**N6.** Curve = ln p(score | person) - ln p(score | clear), 9 fixed bins, made monotone, linear in ln(score) between bin centres, one curve for 250-450 m and one for 450-800 m, capped at what the number of clear places can support. Fitted on DEV persons (`far` beyond 250 m + `dark`) and the 1000 DEV fresh clear places.
- Strong answer = score above t; t = lowest of 0.05, 0.075, 0.1, 0.15, 0.2, 0.3 with at most 1 of 1000 DEV clear places above it.
- **Pass: on CHECK at least 60 % of the 48 persons beyond 250 m (29) above t, and at most 1 of 1000 fresh CHECK clear places.** CHECK is read once.
- Caution: those 48 scores were known at 0.05 before (35 of 48), so the new evidence is the clear places, the dark and the real persons.
- Reported beside it: the same for v25's stack of 3 aligned crops (v25 as it runs; where 3 frames exist), v25's step on the same places, and the cost of the evidence in bits (Cllr, lower is better) for the step and the curve.
- If N7's pick is not x4, the fit and the CHECK reading are repeated once on the picked crop.

**Limits known now.** Clear places are strongly dependent (few scenes), so 1 in 1000 is not a field rate. Ride places lie beside the track. Shrinking a near scene keeps its near perspective. The RailGoerl24 persons wear similar clothing.
**Cost cap.** 30 GPU minutes, under 4 GB, one process.
