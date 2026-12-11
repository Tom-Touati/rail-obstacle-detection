# v29 plan (2026-12-11), frozen before the suite is run

**v29 = v16 + the blob objects without radar of v26d.** Code: `solution_v26/` exactly as tested in v26d (commit db21e73, hashes below), run with `V26_BLOB=1` and the far crop off. With the far crop off the rest is v16. It only adds rows `b<n>` (obstacle or person, 60 %); no row of v16 is changed. Reference: v16.
A candidate for the user to decide on; `solution/` and the submission are not touched.

**Known before:** v26d failed one of its marks (a gate whose lowest bar hangs above the ground is placed 5-8 m too far). On top of v28 it raised hazards alarmed on scenes A-J from 19 to 23 of 30 for 7 s more false alarm (main conversation). The stress packages (night, fog, dusk, rain, glare, compression, lens, shake, ...) were never run with any blob version:
false holes there are the main risk.

**Test, once:** all 83 packages (ride, scenes A-J, 72 stressed ones) on the CPU server with the stored masks, `eval/run_suite.py` and `eval/own_eval.py` as for every earlier candidate (alarm = confidence 0.3 or more, 5 m / 3 % rule, hazards = `suite_table.per_label`). v16: the stored results of the same suite (178 of 289 hazards alarmed, 329 s).
The scorer is used as it is: pasted objects stand 4 % too far for the camera, so some correct blob rows count as false alarms against v29.

**Marks**
1. Hazards alarmed in the suite: at least 188 (v16 + 10).
2. Seconds under false alarm in the suite: at most 10 % above v16 (329 s, so 362 s).
3. No person's first steady alarm is later than with v16, in any package.
4. Ride: at most 1 frame more with a false alarm on something that is no hazard; no wrong 'person' row.
5. Switched off byte-identical to v16 (ride and one stressed scene); causality check passes.

Reported without a mark: misplaced and second rows, results per stress type, ms per frame on an idle core, at least 20 new false or misplaced rows looked at by eye.
