# d_dips: why v38e's confidence dips on the ride's objects, and what fixes it (13 Dec 2026, branch exp/conf-dips in night_b)

Study only. Nothing in `solution/`, `results.csv`, `REPORT.md` or the other agents' branches was touched. evaluate.py was not read or run.
Code: `eval/dips/diag_dips.py` (diagnosis + replay), `eval/dips/plot_dips.py` (picture), switches `miss_hold` and `conf_clamp` in
`eval/harness/variants/all30.py` (default off), variants `d38h` / `d38o` / `d38c` (= v38e + one switch each). Picture: `d_dips.jpg`.

## How the confidence is made (v38e, for the ride's echoes)
conf = sigmoid(Lp); Lp follows L = radar term + camera term, at most +0.6 / -0.12 per picture. With `sw_safe` a listed echo has no clear-look
term and no infrastructure penalty, so for the five ride echoes L is exactly radar + cam. Replaying that from the live run's side log
(`runs/night2/live_v38e/side.jsonl`: per row `radar`, `cam`, `seen`) reproduces the published confidence to 0.002 on all five echoes,
so every dip can be split into its terms without re-running anything. True range (axis only) from `runs/err38e/object_rows.csv`.

* The 0.40 shelf is the radar term at its cap R_CAP = -0.4 (sigmoid 0.40), reached after 4 reports. It never moves after that.
* The camera term `cam` is CAM_MAX x a running mean (ALPHA 0.1 per picture) of the picture's score. Until a track has WAS (own evidence
  >= 0.25), a picture in which no detector hits it is scored 0 and the mean falls 10 % per picture. sw_safe removed the clear-look term
  for listed echoes, so every one of these falls is a picture with **no hit**, never a negative look.

## 1. Diagnosis: 0.05-or-more dips (peak to trough) on the workers, tripod and switch-2 echo

Checks first:
* **Radar term:** it fell in **0** of 33 dips. In all 33 the camera term fell (by -0.2 to -0.7 log-odds).
* **Far-crop budget:** the far crop takes the 4 nearest confirmed echoes in 200-700 m. No picture had more than 4 echoes in that band (0 pictures).
  So the far crop ran on every listed echo in its band in every picture. The zoom is fixed (x4, 96 px source crop). There is no per-echo zoom
  change and no rotation.
* **Hand-over far crop -> whole frame:** happens at 200 m. It caused 1 dip, on switch 2 (0.57 -> 0.40 at 239-98 m). The workers already had
  whole-frame person pieces by then, and the tripod's camera evidence was gone before 200 m (see below).

| cause (v38e) | near worker r3 | far worker r1 | tripod r0 | switch-2 echo r2 | total |
|---|---|---|---|---|---|
| far crop looked, no peak this picture (per-picture flicker of the far-crop person peak around its level 0.025) | 4 (depth sum 0.30) | 0 | 7 (0.61) | 7 (0.58) | 18 |
| still seen, but a weaker score or a smaller share of the body | 0 | 2 (0.19) | 1 (0.06) | 1 (0.17) | 4 |
| occlusion / ownership: the far worker gets nothing while the near worker is hit in the same pictures (inferred, not checked picture by picture) | 0 | 2 (0.18) | 0 | 0 | 2 |
| evidence gone: no detector hits for many pictures (far-crop peaks stopped; whole frame / strip detector not yet resolving it) | 0 | 0 | 3 (0.24; incl. the flat 0.42 from 368 to 252 m) | 3 (0.28) | 6 |
| hand-over far crop -> whole frame | 0 | 0 | 0 | 1 (0.17) | 1 |
| radar term fell | 0 | 0 | 0 | 0 | 0 |
| crop misplaced (range / lateral) | not seen: the crop stays on the echo (the misses are spread over the band, not one-sided) | | | | 0 |
| **dips** | **4** (max 0.13) | **4** (max 0.10) | **11** (max 0.16) | **12** (max 0.17) | 33 |

Per-dip rows (range, peak -> trough, change in each term, detectors that hit in the 15 pictures before): `eval/dips/out/dips.json` in the branch (harness variants: `eval/dips/out/h/*_dips.json`, their eval30.json files beside them)
(`python eval/dips/diag_dips.py side.jsonl object_rows.csv out.json` prints them).

**What it means.** The dips are **missing pictures** in a weak evidence stream that is forgotten at 10 % per picture. They are not real
negative evidence: there is no clear look, and the radar term is flat.
* The far-crop person peak beyond 400 m is near its level. It fires in only some pictures, and the mean falls in the pictures between hits.
* The **same kind of evidence lands on the empty switch-2 echo.** It got far-crop peaks in 2-13 of the 15 pictures before each of its dips,
  as often as the workers did. Before about 480 m, the camera evidence cannot tell a worker from the switch echo in front of them.
* The tripod's flat 0.42 from about 370 to 250 m is real absence. No detector hits it there: the far-crop person peaks it drew at 700-440 m
  stopped, and the whole-frame pieces and strip regions start only at about 240 m.

## 2. Fixes tested

Fixes that act on the cause, "a miss is treated as negative evidence":
* **miss_hold='all' (d38h):** a picture with no hit on a listed echo and no clear look holds the camera mean. Missing, not negative.
* **miss_hold='own' (d38o):** the same, but only while the track's newest hit was its own (a body with pi >= 0.5, a hole, or a strip region).
  A track whose evidence was a share of a body that another track may own forgets as before.
* **Baseline: conf_clamp (d38c):** the published confidence never falls while the radar lists the echo.

None of these adds a number.

Not tried, with the reason:
* **Far crop on every echo / fair rotation:** it already runs on every echo, because the budget never bound.
* **Overlap band at the hand-over:** only 1 dip comes from the hand-over, and it is on the empty switch. Bridging it would raise that echo.
* **Slow-decay memory (A_HOLD 0.01, the existing 20 s rate) instead of a hold:** replayed. It removes fewer dips than the hold, and its costs
  are similar.
* **Accumulated radar evidence instead of the 0.40 cap:** the radar is range-only and gated to our track. An empty switch's echo is listed
  just as steadily as a worker's (switch 2: 101 s), so an uncapped term would raise the switch echoes exactly as much as the workers.

### Ride

The numbers come from the harness rows of each variant (stored masks, `eval30.py --ride-only` at the branch's code), with my dip metric run
on those rows. The replay of d38h and d38c from v38e's side log agreed with their harness rows to 0.002 in d38h.

Columns:
* s >= 0.68 / 0.50: seconds at or above that confidence.
* lasting 0.68: the range from which the confidence stays at or above 0.68 to the end, a proxy for the eval30 classification point
  (452 / 385 m in v38e's eval30 at threshold 0.68).
* Alarm ranges at 0.30 (783 / 926 m) and the switch echoes' alarm seconds at 0.30 (101 / 9.8 s) are **the same in every variant**: all of
  them sit on the 0.40 shelf, which is above 0.30.

| variant | dips near / far / tripod / sw2 | max depth | lasting 0.68 near / far / tripod | switch-2 s >= 0.68 | switch-2 s >= 0.50 | switch-2 peak |
|---|---|---|---|---|---|---|
| v38e (live run = harness rows) | 4 / 4 / 11 / 12 | 0.17 | 472 / 392 / 241 m | 1.0 s | 24.0 s | 0.71 |
| d38o miss_hold='own' (harness) | 4 / 4 / 10 / 12 | 0.16 | 472 / 392 / 243 m | **12.8 s** | 58.0 s | 0.78 (0.67 from 240 m to the end) |
| d38h miss_hold='all' (harness) | 0 / 1 / 1 / 1 | 0.14 | 506 / 409 / 443 m | **63.0 s** | 81.2 s | 0.86 (0.82 to the end) |
| A_HOLD slow decay (replay only) | 1 / 1 / 2 / 4 | 0.21 | 499 / 403 / 243 m | 30.2 s | 80.8 s | 0.76 |
| **d38c clamp, the baseline (harness)** | 0 / 0 / 0 / 0 | 0 | 496 / 494 / 241 m | **61.8 s** | 80.2 s | 0.71 held to the end |

eval30 ride part, all at the same code (branch exp/conf-dips, `--ride-only`; this eval30 counts false alarms only inside its scored segments,
so its seconds are not the 101 s of v38e's full eval30):

| variant | threshold at the fixed false-alarm point (1x) | workers 'person' (classified) | workers detected at 1x | detected at 0.30 | switches s at 0.5 (scored segments) | findings B / M / m |
|---|---|---|---|---|---|---|
| v38e | 0.68 | 452 / 385 | 472 / 392 | 783 / 926 | 22.2 | 0 / 4 / 13 |
| d38o 'own' | 0.69 | 452 / 385 | 472 / 392 | 783 / 926 | 55.8 | 0 / 4 / 13 |
| d38h 'all' | **0.84** | 452 / 385 | **455 / 388** | 783 / 926 | 63.4 | 0 / 4 / 10 |
| d38c clamp | 0.71 | 452 / 385 | 494 / 492 | 783 / 926 | 63.4 | 0 / 4 / 9 |

Reading the tables:
* **d38h ('all')** removes almost every dip (33 -> 4). But the empty switch-2 echo then sits at 0.82-0.86 for its last 450 m: 63 s at 0.68
  or more, against 1 s. The fixed false-alarm threshold therefore rises from 0.68 to 0.84, and the workers' detection at that threshold gets
  *worse* (472 / 392 -> 455 / 388 m).
* **d38c (clamp)** removes every dip at the same cost: switch 2 is held at 0.707 for 62 s. Its better detection at 1x (494 / 492 m) is luck:
  0.707 sits just under the matched threshold of 0.71. An echo at 0.72 would flip it, so it is not a result to build on.
* **d38o ('own')** leaves the workers exactly as in v38e. Their far-range evidence is never "their own": it is a share of bodies that the
  switch-2 echo in front also claims. It mainly *raises switch 2* (12.8 s at 0.68 or more): the switch echo's own strip regions and rail holes
  on the turnout count as "own". So the ownership test points the wrong way on this ride.

### External, ms per frame
* **External: NOT measured.** On the shared 4-core server one external package took about 560 s per process: 27 packages are hours, not
  minutes. The d38o full run was stopped after its 2 gate packages (x_rg57a_A, x_rg57a_A~n; not scored).
  * Why no external number is needed to reject d38h and the clamp: the ride's empty-switch cost decides that.
  * Expected direction outside: any hold keeps the evidence of a wrongly shared body. This bears on wrong 'person' rows only through the class,
    which these switches do not touch. Not measured.
* **ms per frame:** each switch is one comparison per track per picture (no new stage, no network). Not measured with latency.py; expected
  +0 ms against v38e's 449 ms median live.

## 3. Verdict
* **Why it dips:** the "dips out of nowhere" are the camera mean forgetting at 10 % per picture between hits of a weak, intermittent
  stream. That stream is mostly far-crop person peaks near their level, beyond 400 m.
  * Not a budget limit: the far crop ran on every echo in its band in every picture.
  * Not the radar: its term never moved.
  * Hand-over: 1 dip, on the empty switch.
  * The tripod's flat 0.42 from 370 to 250 m is a real gap: no detector hits it there.
* **The evidence that dips on the workers is the same evidence the empty switch-2 echo gets.** So every memory-type fix, and the monotone
  clamp, steadies the workers and lifts the empty switch by the same amount. The ride's alarm seconds at 0.30 (101 / 9.8 s) do not change,
  because everything already sits on the 0.40 shelf. The switch echo's high-confidence time grows from 1 s to 13-63 s, and the fixed
  false-alarm threshold climbs (0.84 for d38h).
* **Recommendation:** do NOT ship miss_hold or the clamp. The switches stay in all30.py, default off.
  * To make real objects rise steadily, the fix has to make the far-range evidence more specific, not longer-lived.
  * Candidates:
    * pool the far crop's person map over 2-3 aligned pictures before the peak test (it fires on the tripod and in front of the workers);
    * keep the switch-2 echo from collecting shares of the workers' bodies (the assignment / `decide` rule);
    * for the tripod gap, a second near-range object stage around 250-400 m.
  * Pure display smoothing is honest only if the report says it also lifts the empty switch echo.
* **The clamp baseline in one line:** 0 dips, the worker curves look clean, and the empty switch-2 echo is held at 0.71 from 440 m until it
  is passed (62 s at 0.68 or more, against 1 s).
