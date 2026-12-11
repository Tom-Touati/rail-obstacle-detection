# N27 plan: the camera keeps its own list of bodies (frozen before the first N27 run was scored)

**Question.** Radar echoes with nothing at their place still get alarms because they borrow the body of a person who has no echo of his own (or a weak one). Does it help when the
camera remembers every body over time, estimates its place on the line from all frames together, and lends it only to an echo at that place?

**Change.** `solution_n27/` = `solution_v25/` + N9 + `bodies.py` behind the switch `N27_BODY` (0 = v25 + N9, byte for byte). Who gets the credit changes, not what counts as a body.
Place = foot row under a horizon steadied with the image alignment, body height, and the growth of both with the distance travelled; the constant row error (4 px) and the unknown height (22 %) of
each body are left open, so the uncertainty is honest. An echo further from that place than the limit gets no credit. A body without a fitting echo stays the camera's own
object: reported at its own distance as a caution; as an alarm only by v25's own camera-only rule (10 of 12 frames, 20 px tall). Nothing is explained away.

**Data.** CPU replay of v25's stored crop maps and segmentation. DEV = scenes A, F, I. CHECK = scenes B, J, G + a person standing on a switch (SA, SG, SF, SI of N1), each also with a map entry at the
switch (map penalty). The crop maps of added echoes are cut from the stored map of the nearest echo (N10's method). The scenes' persons stand about 4 % too far (N14); the 4 px row term covers it.

**Deciding numbers, v25 + N9 -> N27 on CHECK (scenes B, J, G + SA, SG, SF, SI without map + the same four with map).**
1. Seconds of false alarm on empty echoes (switch 1, switch 2, phantom, added echo): at least one third lower.
2. Alarm seconds on true hazards: at most 3 % lower.
3. No person's first steady alarm (4 of 5 frames) more than 50 m later.
All three = pass. Alarms of the camera's own objects at places with nothing, and cautions, are reported beside them (they must not hide a cost).

**Iterations.** At most 5, chosen on DEV only (same three numbers). CHECK is run once, at the end. The baseline v25 + N9 may be run on CHECK before.
**Report only:** the ride (switch 2, wrong person rows, first steady alarms, alarm share 400-700 m, tripod). It chooses nothing. `evaluate.py` is not read or run.
**Look first:** at least 20 zoomed body tracks over time before choosing and again before reporting.
