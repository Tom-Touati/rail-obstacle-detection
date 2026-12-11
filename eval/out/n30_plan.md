# N30 plan (frozen before its first run, 2026-12-11). One version, one run, no tuning.

**Idea.** Height map of the line ahead from the width of the rail band, added up per place, with covered and widened rows left out.
**Known beforehand:** frames 450-777 were already looked at in N23 and hour 7 (line map without the rules: 1.91 / 2.64 rows), so any result is **indicative only**.

**Version** (all values by reasoning; constants from before: band width 1.70 m, 8.2 px; INS tilt zero 343.5 rows from hour 7, frames 0-449)
- Horizon = N23's image rotation, level from the INS over 50 frames, plus correction(Z) from the map. Heights per 5 m, weights 1 / distance squared, 60-430 m.
- A row is left out if: (a) an object or person pixel lies on the band or within half a band width beside it, or up to 3 rows above / below such a row;
  (b) its width is outside 0.8-1.25 of the median of the 31 rows around it, both taken as share of the height under the horizon; (c) rail pixels within 2.5 band widths are more than 1.15 times
  the band itself (switch, parallel track); (d) it would move the horizon by more than 12 rows from the reference.
- A place counts after 5 frames. Gaps are bridged by a straight line, then a 45 m running mean. The last grade goes on for at most 50 m.
- Correction at most +-10 rows, changing at most 0.2 row per frame (1 row per second) after it first appears. No support: back to the INS horizon at that speed. Beyond 400 m it fades to 0 at 700 m.

**Pass = all three.** (1) Bed row error (N23 truth and score, SD, 100-400 m) on 450-777 at most 2.98 (INS 3.97, -25 %). (2) On 0-449 at most 1.69 (INS).
(3) Covered rows: scenes A, B, G are the same ride frames with pasted bodies, so the horizon must stay the same as on the clean frames. At the bodies' distances (100-400 m)
the change is at most 1.0 row (median) and 3.0 rows (95 %). The scenes cannot judge the feet themselves (placed by other geometry).
**Report-only:** the ride persons' feet at 85-285 m and the nearest echo; replay of v25 + N9 on the ride with and without N30 (switch 2 frames, first steady alarms, share at 400-700 m).
