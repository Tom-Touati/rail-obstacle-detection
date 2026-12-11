N10 code (development only, CPU; none of it runs in the solution)
  outside.py, make_table.py, size_bias.py   numbers of solution_n10/far10.json from the DEV half of v25's FAR windows
  cachenet.py, run_pkg.py, run_all.py       v25 on the CPU with its stored crop maps; keeps the per-frame inputs (rows equal v25's own)
  replay.py                                 the confidence step replayed on those inputs, scored by eval/out/n10_plan.md
  causes.py, fa_where.py, width_info.py     why the alarm is off; where false alarms lie; does the rail-width rule know anything
  clear_time.py, parity.py                  time to clear a false alarm; switches off = v25 byte for byte, switches on = replay
  real_crops.py, make_crops.py              the real network on the CPU for a few frames / for scenes B and J
  run_fresh.py, score_b.py                  second step (N16, N18), eval/out/n10b_plan.md
  ride_report.py, export.py, grid.py        ride numbers (report only) and the picture
Paths in run_all.py, run_fresh.py and parity.py (~/v23/pk, ~/n10) are those of the machine it ran on.
