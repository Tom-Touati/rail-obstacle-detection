# Hindsight labels (our own evaluation; never from evaluate.py)

`objects.json` lists every object found on or within ~2 m of the train's track.

**How objects were found (radar-blind sweep, audit M7).** Every 8th frame (98 of 778 frames, i.e. every 1.6 s),
corridor crop rows 330-560 x columns 440-900, viewed as contact sheets `sweep_0..3.png` (made by the code in the
2026-12-07 session log; one viewer, Claude, checked by the user in review). Found:
- two persons in hi-vis vests standing on the track, visible from about frame 440 (~410 m) to the end;
- a surveying tripod between the rails behind them (frames ~720-776 clearly; earlier as a thin speck);
- turnouts (switch blades, frogs) at frames 0-8, ~360-470 and ~560-700; the train runs over them;
- a white speck beside the left rail in frames 0-24 (paper/bird, off the track), not labelled;
- a road bridge over the line (frames ~0-570), not an obstacle.
Nothing else on the track. The radar's five tracks are exactly the persons, the tripod and two of the turnouts.

**Positions.** Persons: camera foot rows at 35-135 m (`eval/foot_rows.py`, checked on `feet_a.png`), median of 5-7
frames, flat-ground range with the ballast plane F = 10994 px m; uncertainty about +-1.5 m (F 1.5 %, horizon jitter)
plus the grade effect (`eval/grade_effect.py`, under 1 px at the end of the ride). The radar's still-object positions
are kept as `s_radar_m` and differ by 1.6-2.1 m. Tripod and turnouts: radar positions (identity from marked frames,
`mark_frames.py`).

**Identity of radar tracks.** `mark_frames.py` draws each track's ground point on full frames: `marks_late.png`
(frames 640/700/740) and `marks_t4.png` (480/540/565).
