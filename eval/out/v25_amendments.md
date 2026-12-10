# v25 amendments (dated, each before the scoring it affects)

## A1 2026-12-10: refocus on FAR objects (user request, through the coordinator). Written before any v25 detection score; no v25 crop segmented yet

Alignment (step 1) and the candidate / final-test sections of the pre-registration stay. The sets, measure, iterations and selection rule are REPLACED by this:

**FAR set** (`eval/v25_far_set.py`, seed 25). A window = 10 consecutive frames ending at the decision frame, one object or one clear place, at range Z
at the last frame. Bins 150-250, 250-350, 350-450, 450-600, 600-800 m (a 1.7 m person: 53-32, 32-23, 23-18, 18-13, 13-10 px). Per bin and
split: 15 object windows + 30 clear windows (more clear windows than asked, because a false-alarm rate cannot be fixed on 15).
* 5 of 15: real persons of OSDaR23 (DEV sequence 14; CHECK 13, 1, 15), shrunk to the pixel height, with the per-frame shift, blur, noise and JPEG
  as in the pre-registration. These have 10 Hz frames (1 s), the ride windows 5 Hz (2 s).
* 7 of 15: persons pasted on ride background with `paste_real` of PR #190 and its chosen settings. Cut-outs: RailGoerl24 persons (even scenarios DEV, odd
  CHECK), never the ride's persons. 3 of 15: a non-person object (drawn barrier 1.0 m / drum 0.9 m in DEV, tripod 1.6 m / block 0.6 m in CHECK), same renderer. DEV = first half of the odometer, CHECK = second.
* **Paste anchoring.** The foot point in each past frame comes from direct frame-to-frame registration on HALF B of the corners (40 px checkerboard); the aligner
  under test may only use HALF A, chained. Check reported with the table: offset between paste and aligner (should equal the measured 0.1-0.3 px)
  and between paste and the INS geometry (should show the px-level jitter).
* Clear windows: ride background (20 of 30) and OSDaR23 ego track (10 of 30). Excluded: ranges within 30 m of a hazard of the ride, and places where the image of a hazard
  nearer than 800 m falls in the test window (hazards beyond 800 m are 10 px or less and are ignored).
* Report-only: the ride's two persons, tripod and turnout 2, one window per bin each where they exist.

**Score.** For each crop the normalised person probability per source pixel. Score of a place = the mean over a person-shaped box (0.35 hp x 0.9 hp above the foot), maximum over foot offsets within the
solution's own gate (row `row_tol(Z)`, lateral 1.6 m). Same box and gate for all methods. Non-person objects use 1 - background probability, with their own threshold.
**Methods:** a whole frame, last frame; b x4 crop, last frame; c aligned mean, N = 3, 5, 9, robust weights; c' aligned median of 5 and non-local means of the mean (N = 5); d multi-frame super-resolution (iterative
back-projection on the x4 grid), N = 5, 9; e mean of aligned probability maps, N = 3, 5, 9; f track-before-detect: per-frame log-likelihood ratio map (ln f1/f0 of the box mean, 8 quantile bins, monotone, fitted on
DEV windows only), summed over the 10 aligned frames, then the maximum over offsets; correlation discount from the lag correlation on DEV clear windows (a constant factor, so it does not change the ranking; it matters in the solution); g the best of c/d
(by DEV) per frame, then f. Controls: c with the v24 geometry.
**Operating point:** threshold per method = 5 % of the clear windows, pooled over bins. DEV: own threshold. CHECK: (i) at its own 5 % (headline, equal false alarms) and (ii) with the DEV threshold (transfer). Detection per bin with
Wilson 95 % intervals; range of 50 % and 90 % detection from a logistic fit on ln Z with a bootstrap over windows.
**Selection:** best mean detection rate over the bins beyond 250 m on DEV (persons), provided that on CHECK it is not more than 5 points below method b; ties within 3 points go to the cheaper method. Iterations: at most 8 changes after the first table, stop
after two without a gain of 3 points; logged.
**Evidence weight in the solution (replaces the p1 / p0 rule):** the crop evidence is one extra term in the log-odds of a radar object, recomputed each frame (not summed in `cam_lo`, because the method already accumulates): 0 below the DEV 5 % threshold; above it
ln(TPR_low / FPR_up) at that threshold, TPR_low = Wilson lower bound of the DEV person detection in the object's bin, FPR_up = Wilson upper bound of the pooled DEV clear rate, limited to [0, 2]. The whole-frame evidence is unchanged.
Frames with an existing whole-frame person blob for that object get no extra term.

## A2 2026-12-10 (before any v25 detection score): DEV non-person object

The drawn set's barrier is a cut-out of a ride frame, so DEV uses the drawn pole (2.0 m) and drum (0.9 m) instead of barrier and drum.

## A3 2026-12-10, AFTER the first FAR table (`eval/out/v25_far_table_first_invalid.md`), before the second

The first table is void; two defects of my set and scorer, none of them a method choice:
1. **"Clear" windows contained the ride's real persons.** CHECK clear windows came from the second half of the ride. The exclusion rule (30 m of range, foot row) misses that a person 200-400 m ahead stands IN FRONT of a
   farther clear place and fills its image box. 35 of 150 CHECK clear windows scored on those persons, so the CHECK threshold was set by real people (clear rate 29-43 % at the DEV threshold, 0 of 150 in DEV). New rule: ride windows (clear and paste
   hosts) only where the nearest hazard is >= 800 m ahead (odometer < 342 m); DEV = first half of that stretch (0-171 m), CHECK = second half. The two halves see some of the same distant scenery, so the ride part of CHECK is only
   weakly independent; the cut-outs, objects and video sequences stay disjoint.
   The same mistake is in v24's far study: its "clear-track false person rate" at 200-700 m (9 % / 7 %) splits into 0 of 409 really clear places and 72 of 488 places with a ride person in the box.
2. **f could not work:** quantile bins put every edge below p = 0.001 (nearly all box means are about 0), so the sum saturated and all windows tied. Bins are now fixed at p = 0.003, 0.01, 0.03, 0.1, 0.2, 0.35, 0.5 (a priori), still fitted on DEV.
Non-local means is dropped (286 ms CPU, no gain over the plain mean in DEV). g uses d with N = 5 (best merge in the first DEV table), rolled over 6 frames (10 frames of history in total). Added output: share of non-person objects scored as person.
Everything else (score, operating point, selection rule) is unchanged.

## A4 2026-12-10, after the second (valid) FAR table, before the runs below

1. **Reporting only (user request):** "share of available distance used" = range of the first steady alarm (4 of 5 frames, confidence >= 0.3) / a reference range, next to the absolute range and as seconds late. References on the ride: first radar echo (815 m near, 960 m far) and the eye in a
   zoomed crop (about 800 m for both; one reader, hindsight). FAR windows: pixel height is the common axis. No criterion or rule changes.
2. **Selected method by the rule of A1: f:10** (x4 crop per frame, evidence of 10 aligned frames added). DEV mean beyond 250 m: g 92, then f:10, e:3, e:5, e:9, d:5 90 (ties within 3 points: cheaper wins; g and d need about 100 ms CPU more per crop), b 88.
   CHECK: f:10 94 against b 83 (not below). Among the equal-cost e and f the choice is f because its sum is the form the solution needs; on these data e:9 is as good.
3. **Smearing diagnosis:** the aligned mean of 5 (perfect geometry = the measured aligner) with extra per-frame shifts of sd 1, 2, 3.7 px on the FAR set persons (methods `inj1:klt:5`, `inj2:...`, `inj3.7:...`), report only. The pre-registered wording (15-point rule) is kept.
4. **Iteration 1 (one change): colour cue.** On the aligned mean of 5 frames (source px, Lab colour): Mahalanobis distance of the mean colour of the person box from the local background ring (box 2.5 x as wide and 1.3 x as high around it, the box itself left out), square root, maximum over the same gate. LLR bins at 2, 3, 4, 6, 8,
   12 fitted on DEV; added to the sum of f:10 with its own LLR once (it is one measurement, not ten). Adopted only by the A1 rule (DEV gain >= 3 points beyond 250 m, CHECK not more than 5 below). Reported apart for cut-outs with and without high-visibility or saturated clothing (median saturation of the cut-out above / below 90 of 255).
   The idea came from the ride's two persons (yellow vests), so a ride gain from it would not be a held-out result.

## A5 2026-12-10, after the second FAR table and the colour iteration, before the third FAR table (flaw found by the coordinator on the image grid)

The ride's real persons and tripod are visible as 7-10 px figures at the end of the track even 800-1140 m ahead; A3 ignored them. Computed without any distance limit: they fall inside or near the scoring gate (box rows and columns, 2-3 px margin) in **194 of 200
ride clear windows** and **98 of 100 ride-hosted pasted windows** (the rest: bin 150-250 m). The second table is therefore superseded (`v25_far_table_contaminated.md`), although on clear windows their effect was small (above the f:10 threshold: 1 of 94 in DEV, 4 of 96 in CHECK; video clear windows: 4 and 3 of 50).
No on-track place of the ride is free of them, so replacing like for like is impossible. New rule for ride windows (clear and pasted): the tested place is moved sideways off the track centre, left or right at random, by 45 px + 1.14 hp at the decision frame (same lateral metres in the past frames), so the gate cannot
reach the track end. Those places hold ballast, the next track, vegetation and masts: harder negatives than the track itself, and the pasted persons stand beside the track. Video windows are unchanged and are now also reported apart (real persons only, real clear places only).
Rerun: a, b, c:klt:5, c:klt:9, c:v24:5, d:klt:5, e:3, e:5, e:9, f:5, f:10. Not rerun: median, d:9, c:3 (never ahead) and g (it was ahead of f:10 by 2 points, inside the 3-point tie, and costs 100 ms CPU more; 7 GPU minutes saved). Same selection rule; if the winner changes the new one is used.
Iteration 1 (colour cue) is rejected: f:10 + colour = f:10 on DEV (90) and CHECK (94); colour alone 62 / 83. It is not rerun.

## A6 2026-12-11, after the third FAR table, before any run of `solution_v25` with the switches on

1. **Winner by the frozen rule changes from f:10 to e:3** (mean of the aligned probability maps of the last 3 crops). DEV beyond 250 m: e:5 92, e:3 and e:9 90, f:5 / f:10 / b 88, c:5 and d:5 85. Within 3 points of the best: e:3, e:5, e:9, same cost per frame, e:3 keeps the least history. CHECK: e:3 81, b 79 (not below).
   The lead over one crop is 1 of 48 persons in each half: on the clean set **no multi-frame method is measurably better than one x4 crop**. The candidate is still run as the protocol says.
2. The exclusive assignment of the pre-registration stays in force with the A1 weight, made precise here: each track's crop evidence has a place in the image (the box of its maximum). Places of two tracks that overlap (columns closer than 0.35 hp, more than half of the smaller box height shared) are one person: the track with
   the smaller foot-row misfit / `row_tol` keeps it, the others get no term. A place that overlaps a whole-frame person blob assigned to ANOTHER track gets no term either.
3. The per-window threshold (5 % on DEV clear windows) lies at a very low probability (see far25.json), because clear places score almost 0. On the ride the term is drawn anew every frame, so a steady weak response counts in full. This risk is stated before the run; nothing is changed for it.

## A7 2026-12-11, before FINAL: code check on the ride, nothing changed after it

`eval/v25_online_check.py` compared the online crop score with the offline one at the report-only windows of the ride's two persons (correlation 0.991, median difference 0.006). Its output also showed the terms per track: between 400 and 700 m the gates of the two persons, the tripod and turnout 2 cover the same image
place, and the term often goes to turnout 2. I expect false alarms from this. The method is NOT changed, because that would be tuning on the ride; FINAL is run as frozen.

## A8 2026-12-11, while FINAL is running, before any FINAL output was read: independent review

Review by a separate agent (code and protocol only). Nothing in the candidate, the thresholds or the criteria is changed. Recorded as known limits: (1) the 5 % threshold does not transfer: e:3 fires on 23 of 150 CHECK clear windows (15 %, 10-22 %), above the 9.3 % bound in the evidence weight; (2) the person step has no forgetting beyond
565 m, where v16 never updates it, so a person label can stick there; (3) the FAR placement error is smaller than the real one in the column (6-9 % of old-geometry pairs fall outside the gate); (4) windows are strongly dependent (5 different real people in CHECK, about 20 s of ride per split), so all intervals are too narrow;
(5) the whole-frame method is handicapped in the video windows by the mosaic; (6) a free whole-frame person blob does not block the crop term (A6 wording, narrower than the pre-registration); (7) the 3-crop threshold is also used with 1-2 crops.
The final scorer was committed before any FINAL output was read; it now shows that the crop pass ran. "Person coverage at 400-700 m" = rows of any class at confidence >= 0.3 on the person, as in every earlier candidate. The smearing doses of A4 were run on the second set only and are reported with that caveat.
To stay within the GPU cap, FINAL was stopped after 14 minutes and continued with the missing packages only, v25 first and v16 (no GPU) after it. No package is run twice; no result had been looked at.

## A9 2026-12-11, during FINAL, before any FINAL output was read: resource cap and crop cache

The GPU cap is raised from 2 to 3 hours of wall time (coordinator; the 2 hours were its own limit). Criteria unchanged. The remaining packages run through a logging wrapper (`eval/v25_logged_perception.py`) that calls the unchanged `solution_v25` code and stores every crop's person map, place and score for reuse by later candidates.
Packages that finished before this are run a second time only to fill that cache; their first result counts, and the two result files are compared byte for byte.
