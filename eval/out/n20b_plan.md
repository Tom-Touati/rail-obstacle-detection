# N20b: the average of both networks as the far-crop person term (plan, frozen before any suite or ride score of it)

**Question.** Does the graded evidence of the average (v25's crop score and N20's tiny-person network) cut the suite's false alarms without losing hazards, when it replaces v25's yes/no step?

**Versions**, all replayed on the CPU from the same stored inputs: v25; N9 alone (`N9_SIZE=1`, N1 off); **N20b** = N9 + the average (`N20_AVG=1`). Switches off must give v25's rows byte for byte.
**The term.** a = N6's curve of v25's score (mean of its aligned crops), b = 4.451 z + 3.603 with z the network's highest log-odds in v25's gate (newest crop), average m = (a + b) / 2. Evidence = monotone curve of m, fitted like N6's curve on N20's DEV outside data only (355 persons, 1,700 clear places; `avg20.json`):
near (below 450 m) 0 up to m = 0.5, 0.15 at 1, 1.4 at 1.75, 2 from 2.2; far 0 up to m = -0.4, 0.5 at 0.25, 1.1 at 1, 2 from 1.4. Only the positive part, at most 2.0 = v25's own limit. v25 itself: 2.0 / 1.9 / 1.4 as soon as its score passes 0.002.
The place of the person comes from the network that is surer; its size (for N9) from v25's map if v25 sees something there, else size does not count. Everything else as v25 + N9. Nothing here was set on the scenes or the ride, and nothing is changed after the first number.

**Data.** The 83 packages of v25's final test: ride, ride under 18 conditions, scenes A-J, their 54 stressed versions; 289 hazards. Scored with `eval/own_eval.py` and `suite_metrics` as in v25's final test.
**Pass, all three on the 83 packages:** (1) false-alarm time at least 20 % below N9 alone; (2) hazards alarmed at most 3 below N9 alone; (3) share of frames with an alarm for persons at 200-700 m (all persons that count in `suite_metrics`, frames pooled) not below N9 alone.
**Reported:** the same for v25, for A-J, for the stressed scenes and for the ride packages separately; wrong person rows; mean first steady alarm per person; false alarms by object. The plain ride is report-only.

**Limits known now.** The network saw clear ride background of frames 0-449 in training, and the scenes are pasted on that ride, so its false alarms there are partly in-sample. The scenes contain the ride's two real persons behind switch 2. Pasted persons fire the network less than real ones (N20).
