# N10, second step: N10 + N16 (strict start, easy hold) + N18 (the map must not push down a person). Frozen before any score on the material below

**Why.** The idea agent's replay of v25 on scenes A-J: alarm on at 50 % in 3 of 5 frames, off after 2 s below 20 %, gave persons 35 to 43 % and false alarms 176 to 90 s, but with the map penalty on a person
standing at a mapped place 35 to 20 %, with the rule 15 %. The setting was picked on those scenes, so it is fixed here and judged on new material.

**Rules, fixed, nothing is fitted.** N16: the alarm starts when 3 of the last 5 frames are above 50 % and ends after 10 frames in a row (2 s) below 20 %; a "caution" level from 30 % may flicker. N18: the penalty for a mapped structure ends for good once
a camera body was credited to that echo in 3 of 5 frames. N10 = iteration 4 as it stands. A credit goes to one echo per body (N10's averaged size rule); carrying evidence per body instead of per echo is left to N17 / N1.

**New material** (never replayed with a crop by anyone, not used in N10): scenes B and J with 3 persons: B P3 (650 m, no radar echo in the original), B P4 (780 m), J child (820 m, scale 0.65). Each gets a simulated radar echo (scene A's phantom track moved there: "a person standing
on a switch" is one echo at one place). Layouts: no other echo, or one more empty echo 50 or 20 m in front, 50 or 100 m behind: B 9 runs, J 5 runs. Each run is replayed with three maps: none, a mapped structure at the persons, a mapped structure at the empty echo.
Real crops for the person echoes (same network, on the CPU), the empty echoes' maps are cut from them as before.

**Versions.** v25; N10; v25 + N16; N10 + N16; N10 + N16 + N18. Alarm = confidence >= 0.3 for the first two, the alarm state for the others.
**Numbers.** (P) share of frames with the alarm on at 200-700 m, mean over the persons. (F) false-alarm seconds of the empty echoes (frames with a ride person in the row gate left out, as before), also given without and with the map. (C) alarm changes per approach. Also: first steady alarm, caution share.
**Pass for N10 + N16 + N18, all with no map:** P at least v25's; F at most v25's; C at most a quarter of v25's. **Safety, with the map at the persons:** P at most 5 points below the same version with no map.
**Also required:** crop shows nobody: alarm off within 8 s (13 px and larger), from the highest possible evidence.
If N10 + N16 without N18 passes the first part, N18 still decides about use: no version with N16 may go on without it. Scenes A, C-I (used before) and the ride are reported, they choose nothing. Read once.
**Limits.** 3 persons, 2 scenes, one background; the child is the only one far from the others; the simulated echoes copy one noise pattern.
