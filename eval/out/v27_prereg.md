# v27: v25 + v19 + v20 in one candidate. Frozen pre-registration

Status: FROZEN 2026-12-11 before any output of `solution_v27` was scored and before any result of v25's final run was read. SHA-256 in
`eval/out/v27_prereg.FROZEN.txt`. Later changes: dated amendments in `eval/out/v27_amendments.md`. `evaluate.py` is not read or run;
`solution/`, `results.csv` and the other candidates' folders are not changed. v27 is a candidate, not the submission.

## Question and build

User's decision: v25 (v16 + radar-cued x4 far crop over 3 aligned frames) is the base. v19 and v20 are added on top, one at a time. **A part
stays in only if it does not make v25 worse** by the criteria below. v16 is a small reference column. v21, v22, v24 and turnout recognition are left out.

`solution_v27/` (`V27_PARTS`): `''` = v25; `v19` = 0.16 floor at mapped structures, stale still object kept until passed, odometer check (log only), with v19's
own defaults; `v20` = cropped fp16 segmentation + explaining away; `v20seg`, `v20rule` = its halves. A slot for v26 (separate blob and identity terms) is empty.
No constant is changed. Merge bugs may be fixed and are logged in the amendments with the numbers before and after, if any existed.

## Known before this file

* v20 without the far crop (its own live run): first steady alarm near 445.4 -> 437.0 m, far 428.3 -> 430.0 m; far person labelled 'person' from 372 instead
  of 426 m; wrong person rows 0; median 322 -> 204 ms. So v20 is likely to fail P3 or P4 unless the far crop makes up for it. The limits are not softened for that.
* v19 without the far crop: no alarm changes; turnout 2 is reported at 0.16 for 66 % of the ride (below the alarm level). That is reported, not judged.
* v25's own notes (A7) expect false alarms on turnout 2 from the far crop. They belong to the base. Reading v25's final numbers is left until this file is frozen.
* All of this is in-sample for the ride: every part was developed on it. The synthetic scenes were used by earlier versions too.

## Step 0: switches

`V27_PARTS=''` gives the same csv bytes as `solution_v25` with its switches on, for the ride and scenes A-J, on the same masks and the same crop results. `V27_PARTS=''` and far crop off gives v16's bytes (ride).

## Step 1: part by part

Packages: the ride and 8 others fixed here: scenes A, C, E, G; scenA__rain, scenF__fog, scenG__night, scenI__motion. Variants: v25, v25+v19, v25+v20, v25+v19+v20.
v25's numbers come from its own final run, not rerun for scoring. Variants without v20 use v16's masks; variants with v20 use masks made by its own segmenter on the GPU (`eval/v27_seg_cache.py`).
Far-crop network results are stored under the hash of the exact crop pixels, so the same crop is computed once.

Alarm = confidence >= 0.3. Steady = 4 of 5 frames (own_eval's rule). A miss counts as 0 m. Base = v25.

| id | measure | a part passes if |
|---|---|---|
| P1 | ride: frames with a false alarm | <= base |
| P2 | ride: rows 'person' not on a person, any confidence | <= base |
| P3 | ride: first steady alarm, near person, far person, tripod | each >= base - 5 m |
| P4 | ride: first steady 'person' alarm, near and far person | each >= base - 5 m |
| P5 | ride: share of frames alarmed, near, far, tripod | 0-100, 100-200, 200-400 m: each >= base - 0.02; 400-700 m: >= base - 0.05 |
| P6 | ride: median absolute range error of alarmed rows, per object and band | each <= base + 0.1 m |
| P7 | the 8 packages together | hazards alarmed >= base; false-alarm time <= base + 1 s; wrong person rows <= base; mean first person range >= base - 5 m; mean alarmed share 0-400 m >= base - 0.02 |
| P8 | `eval/causality_check.py` logic on the ride (4 cuts) | identical rows |

**Assembly rule.** v19 and v20 are judged alone against v25. If v20 fails, its halves `v20seg` and `v20rule` are judged alone in the same way. Then the passing parts are
put together and judged again against v25. If the combination fails, v19 alone is kept if it passed, else the passing part with the fewest parts. The full v25+v19+v20 is always reported, also if it is not kept.
Speed is reported and not judged, because the user asked for "not worse". If v20 falls out, that costs real-time speed, and the report says so.

## Step 2: final, once, for the kept combination

* 83 packages of the suite, against v25's final run: the same limits P1-P7, with P7 over all 82 non-ride packages (ride stress packages included). Plus P8, and **S0**: 83 packages scored.
* One full live run on the T4, segmenter and crops inside `on_frame`, nothing cached: median and p95 ms per frame against the 200 ms spacing of the frames, and P1-P6 again from that file (reported; the verdict is from the cached suite run).
* GPU limit 1.5 h for everything. Own segmentation of all 43,581 suite frames would take about 2.2 h. If the kept combination uses v20's segmentation, own masks are made in this order until 75 minutes of GPU time are used: ride, the 8 packages of step 1,
  the other clean scenes, then the stress packages sorted by the SHA-1 of their name. The rest run on v16's masks. Both totals are given (all 83; own masks only) and the verdict needs both to pass.
* Reported against v25 and v16, not judged: first report, share of the available distance used (`eval/relative_metric.py`: first radar echo; visible by eye at 800 m), alarmed share and false-alarm rate per distance band, range error, longest gap in the tripod's alarm, rows on turnout 2.

**Verdict.** PASS = all limits of step 2. A pass means "not worse than v25 on these data", not "better".

## Picture grid (rule fixed here)

`runs/v27/v27_grid.png`. Rows: near person and far person at the frames closest to 700, 550 and 400 m; the tripod at its first steady v27 alarm; turnout 2 at the frame closest to 300 m from it; the synthetic false alarm = the longest false-alarm episode of v27 over
scenes A-J at its middle frame. Columns: zoomed picture, v16's output, v25's output, v27's output. Nothing is exchanged afterwards, whatever it shows.
