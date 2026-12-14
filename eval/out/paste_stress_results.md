# Stress test with realistic person pastes (protocol: paste_realism_prereg.md section 7, A4-A5)

Scenes A, B, D (person beside), E, F, G, I, J re-rendered with the chosen paste for PERSON objects only (non-person objects, frames, radar, INS and labels as before;
`eval/inject_synth_real.py`), segmented on the GPU (same model), run with v16 (`solution_v16`) and v20 (`solution_v20`, PR #184) through `eval/run_suite.py`
and scored by `own_eval.py` (alarm = confidence >= 0.3). Nothing in either solution was tuned. Four paste variants:
`old` = the existing packages (opaque paste, cv2 JPEG q90 on the whole frame); `old-same-encoder` = old paste, but frames written exactly like the realistic ones
(host JPEG tables) (A, F, G only; **the like-for-like reference**); `realistic` = chosen setting; `ride-neutral` = chosen setting with contrast 1.0 and no unsharp (A, F, G only).
Entries are "mean with misses counted as 0 m / mean over detected persons (number of persons never matched in brackets)". Full per-scene table: `eval/out/paste_realism/stress_table.md`.

Scenes A, F, G (8 persons, v16):
| paste | person-label m | alarm m | cov 0-100 | 100-200 | 200-400 | false-alarm s |
|---|---|---|---|---|---|---|
| old (q90) | 171 / 228 | 344 / 394 | 0.94 | 0.70 | 0.41 | 41.6 |
| old, same encoder | 227 / 259 | 355 / 406 | 0.94 | 0.70 | 0.38 | 25.0 |
| realistic | 250 / 334 | 309 / 412 | 0.94 | 0.69 | 0.43 | 42.4 |
| realistic, ride-neutral | 196 / 224 | 341 / 390 | 0.89 | 0.57 | 0.44 | 23.8 |
v20 is identical except for the first person-label range: old 171 / 228, same encoder 171 / 228, realistic 209 / 279, neutral 196 / 224.
All eight scenes, old vs realistic (13 persons, v16): person-label 172 / 203 -> 240 / 283 m, alarm 291 / 315 -> 286 / 338 m, coverage 0-100 / 100-200 / 200-400 m
0.89 / 0.59 / 0.33 -> 0.90 / 0.66 / 0.39, false-alarm 60.6 -> 73.8 s (v20 person-label 215 / 254; the rest identical to v16).

Reading: **the old pastes were not optimistic in these scenes.** Realistic pastes were labelled as persons no later than old ones (v16 first-label range did not fall;
the restatement trigger of a >25 % drop in A/F/G did not fire: 250 vs 171-227 m), alarm ranges and coverage are within noise, one far person (hidden to 40 %) is still never matched.
The size of the encoder effect (old q90 vs old-same-encoder: person-label 171 -> 227 m, false-alarm 41.6 -> 25.0 s) is as large as any paste effect,
so differences of this size between package sets are not evidence about realism. The ride-neutral variant (pastes with the ride's own contrast) gives 196 / 224 m, 14 % below the
like-for-like old reference (227 / 259 m), also inside the trigger. Caveat: the realistic pastes are, on the ride camera, busier than the ride's own persons (transfer check),
and eight to thirteen persons per cell, two real people as cut-outs, one camera, one clear block: this is a stress measurement, not an estimate.
