# v27 amendments (dated)

## A1 2026-12-11, 01:50 JST. After the ride rows of v25+v19, v25+v20, v25+v19+v20 and v25+v20rule were read; of the synthetic packages only v25's own scene A numbers had been seen (62.0 s of false alarm against 41.6 s in v16); no v27 variant scored on a synthetic package; nothing of part n6 run

1. **New optional part `n6`** (asked for by the coordinator): the graded far-crop evidence of experiment N6 (`far_evidence.py`, `far_llr.json`, taken unchanged from its branch, called with `frames=3`) instead of v25's yes/no step.
   Everything else of the far crop stays (one body for one track, person step = term / 3). Off by default. N6 failed its own pass rule, so this is a test. It is judged alone against v25 (variant v25+n6, v16's masks) by the same limits P1-P8 as every part, and enters the assembly only if it passes.
   Known before: on 750 fresh clear places v25's step fires on 115 and the curve on 1; it finds 31 instead of 42 of 48 far persons in a single look. So fewer false alarms and later first alarms are expected; a later first alarm fails P3 / P4.
2. **v20 failed P3 and P4 on the ride** (far person: first steady alarm 657.0 -> 651.9 m, limit 652.0; first steady 'person' 657.0 -> 650.2 m). As frozen, its halves `v20seg` and `v20rule` are judged alone.
3. **If the final (step 2) fails**, there is no second attempt: the result is reported as a fail and v27 is not recommended.
4. Scorer faults found by the independent code review, fixed before any package was scored: S0 (number of packages), P8 (causality) and the own-mask subset are now part of the printed verdict; limits are compared with a tolerance of 1e-9
   (no limit was near this); each result carries its parts, masks and code hash, the scorer checks them, and all step 1 variants are run again with the final code.
5. Known limits of the plan, from the same review: a pass is relative to v25, so v25's own false alarms are inherited; sums over many packages can hide a loss in one (the table per package shows it); P6 is silent where a version has no alarms in a band; losses beyond 700 m show only
   through P3; v19's "keep until passed" acts nowhere in these data, and its extra low-confidence rows are not judged; several variants are chosen on packages that step 2 uses again.
6. **An interaction of v25 and v20, disclosed and not tuned.** The far crop can label an empty switch 'person' (ride frame 447, switch 2, 0.45). v20's rule then treats the switch as a resolved nearer person and may take the class evidence away from a real person behind it. The debug output now names the explaining track (`explained_by`).
