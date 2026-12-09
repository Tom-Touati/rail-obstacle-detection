# B3 (#100) results: how often the occluded ("cannot see") rule fires

Pre-registration: `B3_prereg.md` (frozen before the run). Run 2026-12-09, CPU, v16 (the rule's code is identical in
v18/v19), cached segmentation, harness `eval/tests/ride_harness.py`. Full table with every firing:
`<main>/runs/tests/B3/b3_report.md` (2,351 firings listed), numbers `b3_numbers.json`.

## Numbers

**Part 2 (mark).** G3_behind given its own radar track (r35, G3_front's track +4 m): camera cue in 450 frames,
occluded rule fired in **89 (0.198)**. Mark >= 0.50: **FAIL**. In all 89 firings the object in front is G3_front.
Part 2b (report only): rule queried directly at G3_behind's range without the added track: 99 of 450 frames (0.22).

**Part 3 (mark).** Clear-track queries on the clean ride: **0 of 4,423** fired (0 at every Z from 40 to 700 m).
Mark < 0.01: **PASS**.

**Part 1 (report only).** Share of radar-object cue frames with the rule firing:

| case | cue frames | fired | share | firings with a labelled object 0.5-80 m in front |
|---|---|---|---|---|
| ride (clean) | 2506 | 184 | 0.073 | 184 |
| scene A | 2484 | 208 | 0.084 | 24 |
| scene B | 1383 | 185 | 0.134 | 87 |
| scene C | 2436 | 0 | 0.000 | 0 |
| scene D | 2048 | 79 | 0.039 | 40 |
| scene E | 2079 | 140 | 0.067 | 55 |
| scene F | 2519 | 588 | 0.233 | 261 |
| scene G | 2520 | 437 | 0.173 | 285 |

On the clean ride it fires on the tripod in 174 of 758 cue frames (always with the far person 54.6 m in front)
and on the far person in 10 of 644 (near person 24 m in front); never on the near person or the turnouts.
In the scenes many firings have no labelled object within 80 m in front (for example scene A's phantom track,
95 frames, and scene F's R1 / R4): the covering blob is then something farther in front, an unlabelled blob, or a
pasted object outside the 80 m window. The per-frame list is in the run folder.

## Verdict
**FAIL** overall (pre-registered: both marks must pass). The rule never fires on clear track (good), but for a
person standing 4 m behind another it fires in only about 1 frame in 5; in the other frames the object behind
either gets a blob assigned (so the rule is not asked) or the nearer blob does not cover its foot point by the
rule's geometry. It fires far more often on objects 25-90 m behind another object, which is where it was meant to act.

## Deviations (2026-12-09)
- Scenes H and I have no cached segmentation in the main folder (they were segmented on the GPU server only), so
  the pre-registered `run` step stopped at scene H at 2026-12-09 18:03:17 +02:00 (time of the run log, committed as
  `eval/out/tests/B3_run.log`, which holds the FileNotFoundError for `scenH/seg/labels/0000_1791375164981.png`;
  scene G's replay finished 18:03:16). Scenes H and I were dropped at that point, before any B3 number was looked at. Scenes H and I are left out of Part 1 (report only; no mark
  depends on them). The remaining steps were run with the frozen script unchanged, through:
  run at about 2026-12-09 18:04 +02:00 (the `scenG_g3.debug.json` file time; report written 18:05), from the
  worktree root:
  ```
  python -c "
  import sys,os; sys.path.insert(0,'eval/tests'); import b3_occluded_rule as B, ride_harness as H
  B.SCENES='ABCDEFG'
  pk=H.make_package(os.path.join(B.OUT,'pk_scenG_g3'), src=os.path.join(B.SYN,'scenG'), radar=B.g3_radar())
  H.run(pk, os.path.join(B.OUT,'scenG_g3'), seg=os.path.join(B.SYN,'scenG','seg'), debug=True)
  B.report()
  "
  ```
  The ride and scenes A-G replays from the first `run` call (17:58-18:03 +02:00) were kept. (Placeholder command
  and missing time filled in 2026-12-09, audit pass 102 NA3.)

(Run log citation and drop time added 2026-12-09, audit pass 103 OA5.)

## In-sample vs held-out
All in-sample: the ride and pasted objects on the same ride.

## Limits
- G3 is one pair at one spacing; r35 copies the front track's noise exactly.
- "Occluder" is named by the nearest labelled object only (window 0.5-80 m); the actual covering blob is not logged
  by the solution.
- Correct vs false firings are not judged frame by frame (would need per-frame visibility labels).

## Raw outputs scored (sha256, `<main>/runs/tests/B3/`)
```
b4636f3352f06e034b07b07c29289ae4f3ce8918ea39c75599132669f00b6085 *ride.debug.json
560d8a54a0e15ec6b40e489ccb3a96cb21b63009ee9523261d60a08b8ac06261 *scenA.debug.json
67e470aa13f1470564b5b148bd82600eeef75491ea4175e523a4b7ad1ef2adc5 *scenB.debug.json
dc6eb81289b7c5f55454899bdabd986679b0b33cb446a000879312d4121d94bc *scenC.debug.json
9958511cfc5bd08ea4c102053306c40de80e2a3fb36c35102cefe1f5eda1661a *scenD.debug.json
9c5d55dce39c86c45ff3d8297442e7729c3b3d83ddea15c5aff42de9c748e9a2 *scenE.debug.json
5792f73cf780db0f1566053fc476988234485014e5f3796de162cd1a6898c66b *scenF.debug.json
29de20cb717e0c6a0d6ce393af325d17d73998203977d2600db04c35299f14eb *scenG.debug.json
8a8c0724bc93e72227e2aae800f4fda7b4a4ea78d4395b26bb8cbfc1dd939ea3 *scenG_g3.debug.json
2ea34e6bf5eb9939d4016e52d3d42d41c16e28c75f7e2a195ad854fcd9b797b0 *b3_numbers.json
c1f98151a0c3a98277883f9ce0356dbff8db53b111faa39601a9254fc56e0d06 *b3_report.md
```
(B3_run.log force-added 2026-12-09, audit pass 104 PA2: *.log is git-ignored; sha256 782315ad591dd03bb82ecdc7edcec34161150423fd15ec8904ccd41f479c0691.)
(2026-12-09, PR #174 review finding 1: B3_run.log redacted, user name replaced by <user>; the hash above is superseded by a18d2558c5c1ea3bc31843db69dd503f647205ca27021712c26ae022a13d65ce, see AMENDMENT_2026-12-09_pr174_review.md.)

(2026-12-09, note on data links, answering an audit pass 107 question (it was labelled SA4 there; relabelled after audit
pass 108 TA1): B3 created no `__occnoradar` symlinks or files; those come from the GPU batch's test B5. Its only links were the worktree's data
junctions/hard links to the main folder (frames/, runs/, tools/rails/seg_m2f/, eval/synth/, eval/external/osdar23/,
eval/external/railgoerl24/; frames.csv, ins.csv, radar.json, inject.py), made with `cmd /c mklink /J <link> <main>\<dir>`
and `mklink /H` (a later version of `tests/link_data.py` copies the small files instead of hard-linking them, audit
pass 108 TA2); targets are listed by hash in `DATA_HASHES.txt` and
`SEG_DIR_HASHES.txt`. The `__occnoradar` outputs under `<main>/runs/tests/b5/` belong to the GPU batch's B5 test.)
