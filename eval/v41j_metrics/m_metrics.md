# m_metrics: final-report metrics of v41j (the locked submission)

Branch night_b `exp/v41j-metrics` (from exp/v41j 43371e2), worktree `C:/Users/tomto/workspaces/night_metrics`, server `~/night_metrics` (private row
cache `~/night_metrics/x11`, far-crop store `~/night_metrics/nn`). evaluate.py not read or run; nothing tuned on these numbers. Ride labels =
`eval/labels/objects.json` (hindsight); external labels = the eval30 packages' own. Status: written as results came in (14 Dec, 23:00-00:10 UTC).

## 0. How v41j was played outside the live ride

* **Stored RailSem19 outputs** (`eval/rail_models/rs19_store.py`): the live segmenter class itself (`rs19_seg.RS19Segmenter`, RS19_HYBRID=1
  RS19_NOHUMAN=1 RS19_KEEP=1, fp16, same weights `~/night_p2/dl/m2f`) run once over every picture of the ride and of the 27 eval30 packages
  (5,410 distinct pictures; `~/night_metrics/rs19/{labels,rail,human,railc}`). No labels read.
* **Harness form of v41j** (`eval/harness/variants/v41jh.py`): variant v41j + those stored outputs (labels / rail as the masks, human / railc into
  `rs19_seg.LAST`) + the live entry's camera-only output gate (5 pictures, >= 28 m). The far crop (Mapillary), the DINOv3 strip detector, k-NN
  and the naming stages run as in the live entry.
* **Check**: the harness rows of v41jh on the ride are **identical to the live round-2 run (`~/night_v41j/r2/results.csv`) in 778 of 778
  pictures** (id, class, sources, range to 0.1 m, confidence to 0.01). So the external and ablation numbers below are v41j's, not an approximation.
* eval30 changes for this study (default behaviour unchanged): `E30_ONLY` (subset of external packages) and `E30_NOPREFIX` (skip the causality
  prefix play, used for the ablations only). all30: with `far=False` the RailSem19 human confirmation also stops reading far-crop maps (so (e) is
  the whole far crop off). Harness milliseconds do NOT include the segmenter and were taken on a 4-core server shared by up to 6 processes:
  they are not latency numbers (live v41j: 363 ms median, round 2; live v38i: 467 ms).

## 1. v41j on the external recordings (all 27 eval30 packages)

Full eval30 of v41jh (ride + 25 external packages + the causality prefix; `~/night_metrics/e30_full/ERRORS.md`, `eval30.json`), against v38i's
full eval30 (`~/night_v38i/e30_v38i`). Each version at its own fixed-false-alarm threshold from the ride (v41j 0.48, v38i 0.52).

| | v38i | **v41j** |
|---|---|---|
| eval30 findings blocker / major / minor | 1 / 12 / 9 | **1 / 9 / 10** |
| blocker | box of 11 at 59 m, bicycle of 12 at 91 m lost within 200 m | the same two (box 59 m, bicycle 91 m) |
| ride headline: workers 'person' at 1x (thr) | 452 / 385 m (0.52) | **461 / 425 m (0.48)** |
| external persons, radar: classified, median | 4 / 4, 680 m | 4 / 4, 680 m |
| external persons, competing echo 50 m in front: classified, median | 2 / 2, 615 m | 2 / 2, **575 m** |
| external persons, no radar: classified, median | 2 / 2, 206 m | 2 / 2, **162 m** |
| external objects, radar: detected (median) / classified (median) | 8 / 9 (84 m) / 6 (53 m) | 8 / 9 (84 m) / **5 (48 m)** |
| external objects, no radar: detected / classified | 7 / 9 (43 m) / 6 (42 m) | **4 / 9 (0 m) / 3** |
| things with a wrong name at alarm level (radar) | objects 7, persons 2 | objects 6, persons 0 |
| external false alarms, s per min at 1x: radar / competing echo / no radar | 0.66 / 0.0 / 4.45 | **0.60 / 0.0 / 0.65** |
| wrong 'person' events per min: radar / competing echo / no radar | 0.13 / 0.62 / 0.50 | 0.13 / **0.0** / **0.0** |

What it shows: with radar v41j keeps v38i's external results (same blocker, same detection, persons equal), removes the wrong 'person' on the
competing echoes (60_B~g ghost: v38i 'person' on 389 rows) and most no-radar false alarms (4.45 -> 0.65 s/min); the price is in the no-radar
conditions, where the camera-only gate (1 s, >= 28 m) and the hole-cuts-both-rails test cost camera-only detections (objects 7 -> 4 of 9).

Every external thing (first alarm / lasting detection / lasting name, m, at each version's 1x threshold):

| thing | v38i | v41j | later in v41j? |
|---|---|---|---|
| 05a_A person | 419 / 419 / 414 | 423 / 423 / 416 | no |
| 05a_A~n person (no radar) | 177 / 177 / 173 | 144 / 144 / 144 | **yes, -33 m** |
| 05a_B person | 696 / 696 / 682 | 696 / 696 / 682 | no |
| 05a_B~g person (competing echo) | 726 / 726 / 534 | 732 / 732 / **451** | **name -83 m** |
| 60_B person | 795 / 795 / 682 | 782 / **697** / 682 | **detection -98 m** |
| 60_B~g person | 720 / 720 / 696 | 745 / 745 / 699 | no |
| 60_B~n person (no radar) | 241 / 241 / 238 | 180 / 180 / 180 | **yes, -58 m** |
| s29_B person | 692 / 692 / 678 | 692 / 692 / 678 | no |
| 11 box | 99 / 53 / never | 118 / 53 / never | no (lost at 59 m in both) |
| 11 branch | never | never | no (never alarmed in either) |
| 11~n box | 86 / 44 / never | 78 / 42 / never | -2 m |
| 12 wheelchair | 95 / 95 / 88 | 100 / 100 / 83 | name -5 m |
| 12 bicycle | 150 / 84 / 84 | 179 / 84 / **53** | **name -31 m** (lost at 91 m in both) |
| 12~n wheelchair | 43 / 43 / 43 | 57 / 57 / 50 | no (better) |
| 12~n bicycle | 82 / 41 / 41 | **never** | **loses its alarm** |
| 13 bicycle | 67 / 67 / 53 | 65 / 65 / 48 | -2 / -5 m |
| 13~n bicycle | 50 / 50 / 50 | 44 / never / never | **loses its lasting alarm** |
| 14 ladder | 66 / 66 / never | 45 / **45** / never | **detection -21 m** |
| 14~n ladder | never | never | no |
| 46 lying person | 284 / 233 / 54 | 248 / 236 / **212** | name +158 m (better) |
| 46~n lying person | 42 / 42 / 42 | **never** | **loses its alarm** |
| 48 lying person | 389 / 389 / 368 | 384 / 384 / 339 | -5 / -29 m |
| 48~n lying person | 73 / 73 / 69 | 91 / 91 / 86 | no (better) |
| 57a gate | 622 / 574 / 41 | 634 / **514** / never | **detection -60 m, name lost** (name: 134 'person' rows at alarm, v38i 142) |
| 57a~n gate | 110 / 110 / 110 | 48 / 48 / 48 | **yes, -62 m** |

What it shows: with radar no real thing loses its alarm; detection is later on 60_B (-98 m), 57a gate (-60 m) and the ladder (-21 m), and the
name is later on 05a_B~g (-83 m) and the bicycle of 12 (-31 m); without radar three things lose their alarm (bicycle 12~n, bicycle 13~n, lying
person 46~n). The one big gain is the lying person of 46 ('person' from 212 m, v38i 54 m).

**Wrong 'person'**: no wrong 'person' on a real non-person thing beyond v38i's: the gate of 57a is 'person' at alarm level in 134 rows (v38i
142), the lever / gate rows on 11's switch echo carry 'person' (89 rows, both versions); v41j removes v38i's 'person' on the 60_B~g ghost echo.

**The 'empty switch' cost (with radar; ranges of rows on the thing, within 3 % / 5 m; v38i's word there in brackets):**

| real thing | 'empty switch' | 'object on switch' | v38i |
|---|---|---|---|
| 11 branch (on the yard turnout) | **144 - 1 m (84 rows: every row)** | never | 'object at switch' 144-44 m, 'switch (nothing seen)' 43-1 m |
| 11 box | 194 - 104 m (51 rows) | 101 - 18 m (36) | 'object at switch' 194-97, 'object on switch' 95-23 m |
| 12 wheelchair | 112 - 85 m (17 rows) | never | 'object at switch' 112-90 m |
| 12 bicycle (upright) | 194 - 81 m (53 rows) | 79 - 55 m (15) | 'object at switch' 194-97 m |
| 13 bicycle (lying) | 201 - 65 m (80 rows) | 63 - 50 m (9) | 'object at switch' 201-67, 'object on switch' 65-55 m |
| 14 ladder | 136 - 42 m (56 rows) | 40 - 21 m (12) | 'object at switch' 136-38, 'object on switch' 37-14 m |
| 46 / 48 lying persons | never | never | 46: 'object at switch' 295-76 m |

Empty switch / ghost echoes: 54's empty switch echo is plain **'object'** from 573 m until passed (334 rows >= 0.30; v38i 'object' then
'object at switch' from 73 m): the span map with RailSem19 does not see that switch, so 'empty switch' never shows there; 13's switch echo
'empty switch' at 26-22 m (3 rows); 11's switch echo 'empty switch' 228-219 m then 'object on switch', then the lever's 'person'. Ghost echoes
(05a_B~g, 60_B~g) are plain 'object'. So **'empty switch' lands on real things far more often than on empty switches**: every switch-region real
thing with radar gets it first (51-84 rows each, from 112-201 m down to 42-104 m), the branch to the end, while the only empty switch echo with
the word is 13's (3 rows); on the ride only the switch-1 echo r4 has it (33 rows).

## 2. AUC-ROC of the row confidence per object type (ride and external never pooled)

Positives: rows on a labelled real thing of the type (ride: workers = person, tripod = obstacle; external: upright persons, lying persons, the
gate = obstacle, box / bicycles / ladder / branch / wheelchair = small object). Negatives (shared by all types): rows on the empty switch echoes
and switch regions, ghost / competing echoes, and on nothing (camera-only rows on nothing, rows on no labelled thing). Rows within the wide
tolerance of a thing or a bystander but not on it, and (external) rows nearer than the visible track, are left out. Caveat: 11's switch echo carries a
lever / gate the camera names 'person' (89 rows); it is labelled only as a switch, so its rows count as negatives. AUC = Mann-Whitney; cells give AUC
(positive rows / negative rows). Rows of one thing are strongly correlated (5 per second), so the counts overstate the evidence: the ride has 2
workers and 1 tripod, the externals 8 upright-person tracks (3 recordings), 4 lying-person tracks (2 recordings), 2 gate tracks (1 recording),
14 small-object tracks (6 things). Script `eval/harness/m_auc.py` over dumps of `m_auc_dump.py`; table `runs/night2/m_roc.md`.

Ride:

| type | version | all | 0-150 m | 150-300 m | 300-700 m | 700+ m |
|---|---|---|---|---|---|---|
| person | **v41j** | 0.78 (1201 / 432) | 1.00 (274 / 224) | 1.00 (193 / 107) | **0.68** (526 / 101) | no negatives (208 pos) |
| person | v38i | 0.75 (1201 / 378) | 1.00 (274 / 170) | 1.00 (193 / 107) | 0.59 (526 / 101) | no negatives (208 pos) |
| obstacle (tripod) | **v41j** | 0.66 (750 / 432) | 1.00 (87 / 224) | 1.00 (106 / 107) | **0.70** (263 / 101) | no negatives (294 pos) |
| obstacle (tripod) | v38i | 0.53 (750 / 378) | 1.00 (87 / 170) | 0.83 (106 / 107) | 0.23 (263 / 101) | no negatives (294 pos) |

What it shows: on the ride the confidence separates the workers and the tripod from the switch echoes perfectly inside 300 m and only partly at
300-700 m, where v41j is better than v38i (person 0.68 vs 0.59, tripod 0.70 vs 0.23). The 'all' column mixes bands (far positives have no
negatives) and is lower than every band.

External recordings:

| type | version | all | 0-150 m | 150-300 m | 300-700 m | 700+ m |
|---|---|---|---|---|---|---|
| person | **v41j** | 0.93 (2354 / 1696) | 0.97 (362 / 1090) | **0.99** (464 / 310) | **0.99** (1239 / 296) | no negatives (289 pos) |
| person | v38i | 0.94 (2431 / 2433) | 0.99 (367 / 1507) | 0.94 (536 / 496) | 0.95 (1239 / 430) | no negatives (289 pos) |
| obstacle (gate) | **v41j** | 0.80 (456 / 1696) | 0.68 (170 / 1090) | 0.97 (87 / 310) | 0.92 (199 / 296) | - |
| obstacle (gate) | v38i | 0.81 (514 / 2433) | 0.74 (228 / 1507) | 0.99 (87 / 496) | 0.87 (199 / 430) | - |
| small object | **v41j** | 0.70 (573 / 1696) | 0.80 (492 / 1090) | 0.23 (81 / 310) | - | - |
| small object | v38i | 0.72 (671 / 2433) | 0.89 (590 / 1507) | 0.11 (81 / 496) | - | - |
| lying person | **v41j** | 0.91 (425 / 1696) | 0.95 (192 / 1090) | 0.78 (173 / 310) | 0.86 (60 / 296) | - |
| lying person | v38i | 0.90 (451 / 2433) | 0.96 (218 / 1507) | 0.78 (173 / 496) | 0.80 (60 / 430) | - |

Negatives external: v41j empty switch 409, ghost echo 434, nothing 853; v38i 405 / 434 / 1594 (v41j has fewer rows on nothing, mostly
no-radar camera-only rows).

What it shows: externally the two versions rank alike (within 0.02 overall); v41j is better for persons beyond 150 m and worse for small objects
and the gate inside 150 m (0.80 vs 0.89, 0.68 vs 0.74), and small objects at 150-300 m score below the negatives in both (0.23 / 0.11: at 150-300 m the
small things' rows have median 0.40 (v41j), the empty switch echoes (54, 11) 0.63 and the ghost echoes 0.42).

Figure: `runs/night2/m_roc.png` (ROC per type, ride left, external right, v41j solid, v38i dashed, all ranges).

## 3. Ablations on the ride (each turns ONE thing off from v41j)

Ride, harness (= live for v41j itself), eval30 at each version's own fixed-false-alarm threshold (1x = 0.30 s/min alarm on nothing in the
scored segments). Alarm = first row at >= 0.30; 'person' = lasting 'person' range at the 1x threshold; FA events at 0.30 (switches / nothing /
all); camera-only rows = rows without radar (in brackets: >= 0.30); wrong 'person' = rows named 'person' on no worker.

| version | near / far worker alarm (0.30) | near / far 'person' at 1x | thr 1x | near / far detected at 1x | FA events sw / nothing / all | tripod lasting at 1x | camera-only rows | wrong 'person' | switch words on workers + tripod |
|---|---|---|---|---|---|---|---|---|---|
| **v41j** | 783 / 926 m | **461 / 425 m** | 0.48 | 474 / 438 m | 2 / 1 / 3 | 331 m | 54 (7) | 0 | 0 |
| (a) soft foot sharing off | 783 / 926 m | 461 / 427 m | **0.59** | 506 / 519 m | 2 / 1 / 3 | 329 m | 54 (7) | 0 | 0 |
| (b) RS19 human confirmation off (RS19 human fully off) | 783 / 926 m | 461 / 425 m | 0.47 | 476 / 514 m | 2 / 1 / 3 | 332 m | 54 (7) | 0 | 0 |
| (c) hole-cuts-both-rails off | 783 / 926 m | **359** / 420 m | **0.63** | 359 / 420 m | 3 / 3 / **6** | 327 m | **200 (119)** | 0 | 0 |
| (d) edge correction off (EDGE_PX 0 in infra and span map) | 783 / 926 m | 461 / 425 m | 0.48 | 474 / 438 m | 2 / 1 / 3 | 331 m | 54 (7) | 0 | **1,165** |
| (e) far crop off | 783 / 926 m | **never / 46 m** | 0.47 | 152 / 74 m | 2 / 1 / 3 | 331 m | 54 (7) | 0 | 0 |
| (f) DINOv3 strip detector + k-NN off | 783 / 926 m | 461 / 425 m | 0.48 | 474 / 438 m | 2 / **0** / 2 | 331 m | **0** | 0 | 0 |
| (g) sw_safe off | 783 / 926 m | 461 / 425 m | 0.47 | 476 / 514 m | 2 / 1 / 3 (22.4 s/min, v41j 25.0) | 332 m | 54 (7) | 0 | 0 |
| (h) Mapillary whole frame = v38i (its eval30 rows) | 783 / 926 m | 452 / 385 m | 0.52 | 469 / 392 m | 2 / 0 / 2 | 250 m | 0 | 0 | 217 ('object at switch') |

What it shows: on the ride, the far crop (e) carries all the 'person' range, the hole-cuts-both-rails test (c) is what holds the near worker at
461 m (without it the camera-only hole tracks, 200 rows, 3 'nothing' events, push the fixed-FA threshold to 0.63 and the near worker to 359 m), the edge correction (d) changes no
range but without it every worker / tripod row is 'empty switch' or 'object on switch' (1,165 rows), and (a), (b), (f), (g) leave both workers'
'person' range unchanged. The RailSem19 segmenter (h -> v41j) gains 9 / 40 m of 'person' and 81 m of tripod at 1x.

Details per ablation:
* (a) foot sharing off: same 'person' ranges, but the fixed-FA threshold rises 0.48 -> 0.59 (alarm rows on nothing / switches score higher; the cause
  was not traced); tripod named 'tripod' in 110 rows (v41j 44).
* (b) RailSem19 human confirmation off: the near worker is still 'person' from 461 m (round 2 credited hconf for 370 -> 461 m; that gain is in fact
  (c): round 1 had hconf, hole_rails and span_edge all off). Without hconf the near worker has 30 fewer 'person' rows (332 vs 362) and the far
  worker 9 fewer; the threshold drops 0.48 -> 0.47, which lengthens the far worker's 1x detection to 514 m.
* (d) edge correction off: the false 'wedges' far ahead return; the two switch words land on the real things: near worker 102 'empty switch' +
  101 'object on switch', far worker 173 + 137, tripod 252 + 400; switch-2 echo 313 'object on switch'.
* (e) far crop off: the near worker is never 'person', the far worker only from 46 m; alarms unchanged (radar).
* (f) DINOv3 strip + k-NN off: the 54 camera-only rows and the one 'nothing' event disappear, nothing else changes on the ride (every camera-only
  row of v41j on the ride needs the strip detector); its stage is ~60 ms per picture (v38i's quiet harness median 62 ms).
* (g) sw_safe off: same ranges; the switch echoes are lowered by clear looks (switch-2 echo 317 -> 294 rows, alarm time 25.0 -> 22.4 s/min).
  Its purpose (the external branch of x_rg11) is an external question: see section 1.
* (h) v38i: rows from its full eval30 (`~/night_v38i/e30_v38i`).

**Milliseconds per frame.** Not measured per ablation: the harness plays used stored segmenter outputs and ran 3-6 at a time on a 4-core
server (harness medians 124-834 ms, dominated by contention, not by the switch). Known live figures: v41j 363 ms median (p95 415, round 2,
T4), v38i 467 ms (= (h): the Mapillary whole-frame pass costs ~105 ms more than RailSem19). (a), (b), (c), (d), (g) only change logic (~0 ms).
In the harness a switched-off stage still runs where the solution calls it, so (e) and (f) save only on paper: the far crop ~63-66 ms and the
strip detector ~37 ms live (v38e live stage medians, `live_v38e/README.md`); quiet-harness all30 strip stage 62 ms (v38i eval30).

### 3b. The same ablations on the key externals (11, 12, 13, 14, 46, 54; with radar)

eval30 restricted to x_rg11_A, x_rg12_A, x_rg13_A, x_rg14_A, x_rg46_A, x_rg54_A (`E30_ONLY`), each ablation at its own ride threshold, against
v41j on the same six packages (`~/night_metrics/e30x_*`). First alarm / lasting detection (m); 'empty switch' span on the thing.

| thing | v41j | (a) foot off | (b) hconf off | (c) hole-rails off | (d) edge off | (e) far crop off | (f) DINOv3 strip off | (g) sw_safe off |
|---|---|---|---|---|---|---|---|---|
| fixed-FA threshold (ride) | 0.48 | 0.59 | 0.47 | 0.63 | 0.48 | 0.47 | 0.48 | 0.47 |
| 11 box | 118 / 53; empty sw 194-104 m | 104 / 53; empty sw 194-18 m (no 'object on switch') | = | 99 / 53 | = | = | 118 / 53 | = |
| 11 branch | never at 1x; 0.40-0.45, rows to 1 m | = (empty sw to 1 m) | = | = | = | = | = | **falls 0.40 -> 0.15 from 48 m, rows end at 22 m** |
| 12 wheelchair | 100 / 100 | 92 / 92 | = | 85 / 85 | = | = | = | = |
| 12 bicycle | 179 / 84 | 159 / 84; empty sw to 55 m | 182 / 84 | 159 / 84 | = | 182 / 84 | 179 / 84, name 48 (v41j 53); empty sw to 50 m | 182 / 84 |
| 13 bicycle | 65 / 65 | 62 / 62; empty sw to 50 m | = | 60 / 60 | = | = | **43 / 43**, never named; empty sw to 24 m | = |
| 14 ladder | 45 / 45 | 42 / 42; empty sw to 21 m | = | 40 / 40 | = | = | = | = |
| 46 lying person ('person') | 248 / 236 (212) | 231 / 231 (212) | 248 / 248 (212) | 228 / 228 (212) | = | 76 / 76 (**59**) | = | 248 / 248 (212) |
| external FA s/min (6 packages, radar) | 1.95 | 1.36 | 2.0 | 1.02 | 1.95 | 1.78 | 1.95 | 2.0 |

'=' = identical to v41j (first alarm / lasting detection, words).

What it shows: (b) hconf and (d) the edge correction change nothing on these externals (hconf needs a far-crop person at >= 200 m; the
externals' 'empty switch' words come from real yard-turnout spans, not from the far-row edge artefact); (c) costs 5-20 m everywhere (at its much
higher ride threshold, 0.63, which is part of the cause); (e) the far crop gives the lying person of 46 its 'person' at 212 m (59 m without); (f) see below; (a) without foot sharing every
thing alarms 3-20 m later and the 'object on switch' word never fires (the switch things are 'empty switch' to 18-55 m); (g) without sw_safe the
yard-turnout branch of 11 is lowered by clear camera looks to 0.15 and dropped at 22 m, exactly the failure sw_safe was added for, while the ride
gains only 2.5 s/min of switch-echo alarm.

No radar (the camera alone; x_rg05a_A~n, 60_B~n, 12_A~n, 13_A~n, 46_A~n; first alarm / lasting detection / lasting name, m; no false alarm in any
of these runs):

| thing | v41j | (c) hole-cuts-both-rails off | (f) DINOv3 strip off |
|---|---|---|---|
| 05a_A~n person | 144 / 144 / 144 | = | **never** |
| 60_B~n person | 180 / 180 / 180 | = | 104 / 104 / never |
| 12~n wheelchair | 57 / 57 / 50 | 61 / 61 / 61 | **never** |
| 12~n bicycle | never | **51 / 51 / 51** | never |
| 13~n bicycle | 44 / never / never | never | never |
| 46~n lying person | never | never | never |

What it shows: without radar the DINOv3 strip detector carries the camera-only detections (without it the persons of 05a / 60 and the
wheelchair are lost or 76 m later); the hole-cuts-both-rails test costs the upright bicycle of 12 its no-radar alarm (51 m without the test) and
gains nothing measurable here, while on the ride it removes 146 camera-only rows and 3 'nothing' events. With radar, (f) costs the lying bicycle of
13 22 m of detection and its name.

Figure: `runs/night2/m_ablation.png` (near / far 'person' range per ablation, threshold, FA events, camera-only rows, switch words).
