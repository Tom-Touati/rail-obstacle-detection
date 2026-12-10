# Vision-model comparison: results under the frozen protocol

Date: 2026-12-09. Protocol: `eval/out/vision_compare_prereg.md` (frozen), with the dated deviations in
`eval/out/vision_compare_deviations.md`. Scores were computed only by `eval/vision_compare/score.py`, unchanged.
`evaluate.py` was neither read nor run. Nothing in `solution/`, `results.csv`, `REPORT.md` or `DECISIONS.md` was changed.

**Bottom line: no candidate passes.** All 8 frame models and all 3 VLMs are **FAIL** in the primary report. They are
also FAIL in the scenario-excluded report and in the include-pilot report. Every frame model fails P4 (latency), and
every frame model with a threshold fails P3 (added false detections at 0-100 m). Under the frozen rule all candidates
are dropped and nothing is re-tuned.

## 1. Run facts

- Freeze check before scoring: `grep -v '^#' eval/vision_compare/PREREG_FROZEN.txt | sha256sum -c` gave 15 OK.
- Server: Tesla T4 15 GB, torch 2.6.0+cu124, transformers 4.57.6 (`runs/vision_compare/out/env.txt`, `gpu.txt`,
  `pip_freeze.txt`).
- Stage wall times (`stages.txt`; all rc = 0):

| stage | rtdetr | rtdetr18 | depth | owlv2 | vlm_smol | vlm_qwen25 | oneformer | gdino | vlm_qwen2 |
|---|---|---|---|---|---|---|---|---|---|
| time (s) | 277 | 234 | 397 | 723 | 604 | 546 | 800 | 1038 | 378 |
| cap (min) | 10 | 7 | 8 | 12 | 10 | 25 | 30 | 20 | 15 |
| items | 1798/1798 | 1798/1798 | 1798/1798 | **1292/1798 (truncated)** | **328/880 (truncated)** | 880/880 | 1798/1798 | 1798/1798 | 880/880 |
| dtype | fp16 | fp16 | fp16 | fp16 | fp16 | fp16 | fp16 | **fp32** (fp16 dtype error, frozen fallback) | fp16 |
| peak GPU mem (GB) | 1.33 | 1.29 | 1.3 | 1.56 | 1.53 | 7.76 | 1.88 | 2.52 | 4.54 |

- The stages took 4997 s (83 min) in all. GPU budget used: about 85 min of the 150 min cap (`BUDGET_S=9000`), install
  and downloads included. The GPU utilisation log covers 12:24 to 13:48 UTC.
- Two stages were cut at their caps, as the protocol allows, and the cuts are recorded in `<stage>.meta.json`:
  - **OWLv2: 1292 of 1798 images.** Images ran in hash order with external images first, so its test n is smaller
    (for example 219 instead of 249 persons at 14-30 px, and 41 instead of 44 obstacles). It has **no ride images**,
    so its ride row is n = 0.
  - **SmolVLM: 328 of 880 probe answers**, cut at its 600 s cap. Its numbers cover that subset only and are **not
    extrapolated**.
- The SmolVLM log says `do_image_splitting` "is not a valid argument for this processor and will be ignored". The
  frozen "no image splitting" setting may therefore not have taken effect. This is recorded as a fact; it changes
  no verdict (see section 4).
- Disk: raw outputs in `runs/vision_compare/out/` take 848 MB locally and were not copied. `runs/vision_compare/out.tgz`
  was not present. About 4.3 GB was free on C: after scoring.
- Scoring: the partial `eval/vision_compare/results/` folder from an earlier interrupted attempt was deleted. All
  three reports were then rerun from scratch (exit 0 each, `PYTHONIOENCODING=utf-8`).

## 2. Frame models: verdicts (primary report, pilot-seen images excluded per image)

The baseline is Mask2Former (cached labels) on the test set: RailGoerl24 persons 14-30 px **0.66 (Wilson 0.60-0.72,
n = 249)**; obstacles on the corridor **0.68 (0.53-0.80, n = 44)**. "ens" means the candidate OR-combined with the
baseline. CIs are paired cluster-bootstrap 95 % intervals of (ens − base). P3 is given as ens/base false detections
per 100 frames in the 0-100 m band, for the person (p) and thing/any (a) groups. The 100-200 and 200-400 m bands
were 0.00/0.00 for every candidate. P4 is the p95 of the Mask2Former corridor crop plus the candidate, in ms.

Pass marks as frozen in the prereg section 7 (`vision_compare_prereg.md`:203-209) and applied by `score.py`:702/712:
P1 needs n ≥ 30 **and** ens ≥ base + 0.15 **and** a diff CI with lower bound > 0 (0.81 at base 0.66); P2 needs
n ≥ 30 **and** ens ≥ 0.50 **and** ens ≥ base + 0.15 **and** diff CI lower bound > 0 (0.83 at base 0.68). OWLv2
is scored against the baseline on its own truncated subset (P1 base 0.67, so mark 0.82; P2 base 0.66, so mark 0.81).

| candidate | P1 small persons (ens ≥ base + 0.15, CI low > 0) | P2 obstacles (ens ≥ 0.50 and ≥ base + 0.15, CI low > 0) | P3 FD 0-100 m (p; a) | P4 pair p95 (≤ 220) | verdict |
|---|---|---|---|---|---|
| RT-DETR-R50 640 | no: 0.80, CI +0.07..+0.24 | no: 0.75, CI +0.00..+0.16 | no: 20.00/10.59; 64.41/54.41 | no: 264 | **FAIL** |
| RT-DETR-R50 hi (1280x736) | **yes**: 0.85, CI +0.11..+0.32 | no: 0.77, CI +0.02..+0.18 | no: 14.41/10.59; 80.88/54.41 | no: 264 | **FAIL** |
| RT-DETR-R18 640 | no: 0.73, CI +0.03..+0.13 | no: 0.70, CI +0.00..+0.07 | no: 17.21/10.59; 64.56/54.41 | no: 228 | **FAIL** |
| RT-DETR-R18 hi | no: 0.81 (rounded; below the mark unrounded), CI +0.08..+0.26 | no: 0.68, CI +0.00..+0.00 | no: 15.44/10.59; 70.74/54.41 | no: 228 | **FAIL** |
| OWLv2 (truncated) | no: 0.76 vs 0.67, CI +0.03..+0.19, n = 219 | **yes**: 0.83 vs 0.66, CI +0.07..+0.29, n = 41 | no: 12.79/10.59; 66.32/54.41 | no: 637 | **FAIL** |
| Grounding DINO-T (fp32) | no: 0.70, CI +0.01..+0.08 | no: 0.80, CI +0.02..+0.23 | no: 11.76/10.59; 72.50/54.41 | no: 678 | **FAIL** |
| OneFormer COCO Swin-L | no: 0.73, CI +0.03..+0.14 | no: 0.82, CI +0.05..+0.25 | no: 11.18/10.59; 55.74/54.41 | no: 546 | **FAIL** |
| Depth Anything V2-S | n/a (no τ_E met the fit rule) | n/a | yes: clear-probe false rate 0.00 (0.00-0.03, n = 119) | no: 323 | **FAIL** |

- No candidate reaches PROVISIONAL. OWLv2 is the only one with P2 alone, and it also fails P3 and P4.
- The detector P2 numbers measure "finds bicycles". The RailGoerl24 "objects on the track" are bicycles, a COCO class
  (protocol section 5.3). They say nothing about unknown objects.
- The model-alone latencies (median/p95, ms) were: RT-DETR-R50 121/123, R18 90/92, OWLv2 487/490, GDINO 527/532,
  OneFormer 395/399 and depth 160/186. Mask2Former alone took 312-322 ms p95 on the full frame and 140-145 ms on the
  corridor crop. Even the fastest pair (R18, 228 ms) misses the 220 ms mark, because the crop baseline alone uses
  about 140 ms of it.

## 3. Secondary reports next to the main verdict

| candidate | main (primary) | scenario-excluded (`--exclude-pilot-scenes`) | include-pilot (`--include-pilot`) |
|---|---|---|---|
| RT-DETR-R50 640 | FAIL (P1 no) | FAIL; **P1 yes** 0.83 vs 0.62, CI +0.06..+0.39, n = 69 [mismatch: P1 holds only here] | FAIL (P1 no, 0.79 vs 0.65) |
| RT-DETR-R50 hi | FAIL (P1 yes) | FAIL; P1 yes 0.91 vs 0.62, CI +0.10..+0.49 | FAIL; P1 yes 0.85 vs 0.65 |
| RT-DETR-R18 640 | FAIL | FAIL | FAIL |
| RT-DETR-R18 hi | FAIL (P1 no, 0.81) | FAIL; **P1 yes** 0.87 vs 0.62, CI +0.09..+0.45 [mismatch: P1 holds only here] | FAIL (P1 no, 0.80) |
| OWLv2 | FAIL (P2 yes) | FAIL; P2 not assessable (n = 0) | FAIL; P2 yes 0.81 vs 0.65, n = 48 |
| Grounding DINO-T | FAIL | FAIL | FAIL |
| OneFormer | FAIL (P2 no, 0.82) | FAIL; P2 not assessable | FAIL; **P2 yes** 0.83 vs 0.67, n = 52 [mismatch: P2 holds only here] |
| Depth | FAIL (P3 yes) | FAIL; **P3 no** 0.00 (0.00-0.16, n = 20) [small n; mismatch: P3 holds only in the main report] | FAIL |
| SmolVLM (partial) | FAIL | FAIL | FAIL |
| Qwen2.5-VL-3B | FAIL (V1 yes, 0.01, upper 0.05, n = 119) | FAIL; **V1 no** 0.00 (0.00-0.16, n = 20) [small n; mismatch: V1 fails only here] | FAIL (V1 yes, 0.01, upper 0.03, n = 175) |
| Qwen2-VL-2B | FAIL (V1 no, 0.05, upper 0.11, n = 119) | FAIL (V1 no, 0.00, upper 0.16, n = 20) | FAIL; **V1 yes** 0.03 (0.02-0.07, n = 175) [mismatch: V1 holds only here] |

- **No verdict differs between the three reports.** The mismatches are at the level of single criteria, and none of
  them would change a verdict, because P3 and P4 fail in every report.
  For the Qwen VLMs, V3 (hazard yes-rate ≥ 0.60) fails in every report.
- The scenario-excluded set is small: RailGoerl24 test 180 frames, 69 persons at 14-30 px, and no test obstacles.
  Its baseline 14-30 px recall is 0.62 (0.51-0.73), and its false-detection baseline is lower (person 3.81, thing
  27.62 per 100 frames at 0-100 m). RT-DETR still adds false detections there (for example R50 hi: person
  6.67 vs 3.81).
- Deviation WA3 says a candidate whose main-report pass does not hold on the scenario-excluded small-person set must
  be labelled. No main-report pass exists, so this rule has nothing to label.

## 4. VLM verifier (Q1 at its fitted threshold)

| VLM | thr | V1 clear false-yes (≤ 0.05, upper ≤ 0.10) | V2 structures "no" (≥ 0.90) | V3 hazard yes (≥ 0.60) | V4 median s/probe/question (≤ 300 ms) | verdict |
|---|---|---|---|---|---|---|
| SmolVLM-500M (**328/880 answers only**) | 0.55 | no: 0.12 (0.06-0.23, n = 51) | yes: 1.00 (0.86-1.00, n = 23) [small n] | no: 0.39 (0.28-0.51, n = 67) | no: 887 ms | **FAIL** |
| Qwen2.5-VL-3B (research licence) | 0.70 | yes: 0.01 (0.00-0.05, n = 119) | yes: 1.00 (0.94-1.00, n = 56) | **no: 0.22 (0.17-0.29, n = 161)** | yes: 252 ms | **FAIL** |
| Qwen2-VL-2B (Apache) | 0.60 | no: 0.05 (0.02-0.11, n = 119); the upper bound is above 0.10 | yes: 1.00 (0.94-1.00, n = 56) | no: 0.40 (0.33-0.48, n = 161) | yes: 176 ms | **FAIL** |

- In plain words, Q1 ("object on or across the track in the box?") at a threshold strict enough for clear track
  rarely says yes to a person standing in the box.
  - Qwen2.5 Q1 says yes to 0.17 of test person probes and 0.36 of object probes.
  - Qwen2 Q1 says yes to 0.21 of person probes but 0.93 of object (bicycle) probes, so it reacts to the bicycles
    and not to people.
- The person question Q2 does better (post hoc, not a verdict; the frozen rule scores Q1 only). On test person
  probes, Q2 says yes to 0.74 (Qwen2.5 @ 0.60) and 0.78 (Qwen2 @ 0.45), with clear false-yes 0.03 and 0.01.
- SmolVLM is incomplete. Its 328 answers do not cover all probe types evenly (for example, test object probes
  n = 17). It is also the slowest (887 ms per question) and fails on V1, V3 and V4 even within its subset.

## 5. What this means for the open issues

- **A11 (#88, second vision model in parallel).** None of the tested detectors, OneFormer or depth fits next to
  Mask2Former within the frozen 220 ms pair mark (P4; frames arrive every 200 ms) on a T4, and every one that has a threshold adds false detections on
  clear track at 0-100 m.
  - The OR-ensemble of the current model (Mask2Former) with RT-DETR-R50 at high resolution finds more small people:
    0.85 vs 0.66 at 14-30 px (diff CI +0.11..+0.32). RT-DETR-R50 hi alone gets 0.80 (`score.md`:48). It fails on
    added false alarms (+3.8 person, +26 thing per 100 frames) and on latency (264 ms).
  - Under the frozen rule A11 has no candidate to take forward. Any new attempt would need a newly pre-registered
    test, for example with a faster baseline crop or another GPU. That is a new question and not a re-tune of this one.
- **A12 (#90, VLM verifier).** As frozen (Q1 at a fit threshold), no VLM is a usable verifier: hazard yes-rates are
  0.22-0.40 against a 0.60 mark. The Q2 person question looks more promising (post hoc, not a verdict), but it would
  need its own pre-registration. Qwen2.5-VL-3B also carries a non-commercial licence.
- **B13 (#121, the comparison itself).** Done within budget (85 of 150 GPU min), with two stages truncated (OWLv2,
  SmolVLM). Result: all FAIL. The submitted solution (v16) stays unchanged.

## 6. Limits

- **Small bins.** Most obstacle and ride cells have n < 30 and are marked [small n]. The test obstacle set is a
  single scenario ("Gegenstaende auf Gleis2", n = 44) that the pilot had already seen. In the scenario-excluded
  report there are no test obstacles at all, so the obstacle question cannot be answered on data the pilot never saw.
- **RailGoerl24 "objects" are bicycles, a COCO class.** Detector P2 hits show that the detectors find bicycles, not
  that they find unknown objects. Class-agnostic evidence (OneFormer thing 0.82, depth, VLM Q1) rests on the same
  single scene.
- **The ride is in-sample only** (hindsight labels, n = 7-12 per cell). It was reported and never used to choose.
  OWLv2 and SmolVLM have no ride results because of truncation.
- OSDaR23 14-30 px has n = 19 in test and cannot be assessed. P1 rests on RailGoerl24.
- The latency was measured on a T4 with batch 1 and without TensorRT. A faster runtime could change P4, but that
  would be a new test, not this one.
- RailGoerl24 annotation is partial. An unannotated person counts as a false detection for every model alike.
- Grounding DINO ran in fp32 (the frozen fallback after an fp16 dtype error), which makes its latency worse than an
  fp16 run would be.

## 7. Files

- Primary report: `eval/vision_compare/results/score.md`, `score.json`. The VLM V1-V4 values in section 4 come from
  `score.md` section 9 (lines 375-379) only; `score.json` stores just the VLM pass/fail flags and verdicts (its VLM
  `pass_marks` hold no V1-V4 values).
- Scenario-excluded report: `eval/vision_compare/results/exclude_pilot_scenes/score.md`, `score.json`.
- Include-pilot report: `eval/vision_compare/results/include_pilot/score.md`, `score.json`.
- Raw outputs (not committed, 848 MB): `runs/vision_compare/out/`.

## 8. Post hoc: verdicts with latency set aside (owner request on #90)

**Post hoc, not a verdict of the frozen protocol.** On 2026-12-09 the owner wrote on issue #90 that latency is
secondary and no model should be dropped for latency alone (a frame can be skipped or the delay taken; the brake
decision is accumulated over frames anyway). This section re-reads the three `score.json` files written by the frozen
`score.py` (unchanged) and applies the same verdict rule without P4 / V4: frame model = (P1 or P2) and P3; VLM = V1
and V2 and V3. Script: `eval/vision_compare/posthoc_no_latency.py`. Nothing was re-scored or re-tuned. Every check
not met is named in brackets; where P1 or P2 holds, P3 is the binding check. (Corrected 2026-12-09, audit GA2: the
first version of the script showed only P3 whenever P1 or P2 held, hiding P2/P1 failures.) In the scenario-excluded
report P2 has n = 0 (not assessable) and counts as not met.

| candidate | main | scenario-excluded | include-pilot |
|---|---|---|---|
| RT-DETR-R50 640 | FAIL (P1, P2, P3) | FAIL (P2, P3; P3 binding) | FAIL (P1, P2, P3) |
| RT-DETR-R50 hi | **FAIL (P2, P3; P3 binding)** | **FAIL (P2, P3; P3 binding)** | **FAIL (P2, P3; P3 binding)** |
| RT-DETR-R18 640 | FAIL (P1, P2, P3) | FAIL (P1, P2, P3) | FAIL (P1, P2, P3) |
| RT-DETR-R18 hi | FAIL (P1, P2, P3) | FAIL (P2, P3; P3 binding) | FAIL (P1, P2, P3) |
| OWLv2 (truncated) | FAIL (P1, P3; P3 binding) | FAIL (P1, P2, P3) | FAIL (P1, P3; P3 binding) |
| Grounding DINO-T | FAIL (P1, P2, P3) | FAIL (P1, P2, P3) | FAIL (P1, P2, P3) |
| OneFormer | FAIL (P1, P2, P3) | FAIL (P1, P2, P3) | FAIL (P1, P3; P3 binding) |
| Depth Anything V2-S | FAIL (P1, P2: no fitted τ_E) | FAIL (P1, P2, P3) | FAIL (P1, P2) |
| SmolVLM (partial) | FAIL (V1, V3) | FAIL (V1, V3) | FAIL (V1, V3) |
| Qwen2.5-VL-3B | FAIL (V3) | FAIL (V1, V3) | FAIL (V3) |
| Qwen2-VL-2B | FAIL (V1, V3) | FAIL (V1, V3) | FAIL (V3) |

- **Still no candidate passes**, even with latency ignored. Dropping P4 changes no verdict.
- **Frame models fail on P3 (added false detections at 0-100 m; mark: ensemble ≤ base + 0.5 per 100 frames).**
  Every thresholded detector, and OneFormer, adds more than that in every report.
- **Closest: RT-DETR-R50 at high resolution.** It meets the small-person mark (P1) in all three reports (0.85 vs
  0.66 main, 0.91 vs 0.62 scenario-excluded), does not meet the obstacle mark P2 (main 0.77 vs 0.68, mark 0.83;
  include-pilot 0.75 vs 0.67; n = 0 scenario-excluded) and fails P3, the binding check: +3.8 person and +26.5 thing
  false detections per 100 frames at 0-100 m (main). A false-detection filter is the missing piece.
- OneFormer comes closest on P3 (person +0.6, thing +1.3 per 100 frames, just over the 0.5 margin), but its gain on
  small people is too small for P1.
- **Depth** has no fitted threshold (no τ_E met the fit rule), so P1/P2 cannot be scored.
- **VLMs fail V3 in every report** (hazard yes-rate 0.22-0.40 main, 0.28-0.56 scenario-excluded, 0.23-0.42
  include-pilot; mark 0.60). V1 (clear false-yes ≤ 0.05 with Wilson upper ≤ 0.10) varies by report, as tabled:
  SmolVLM fails it in all three; Qwen2-VL-2B fails it in main and scenario-excluded and passes in include-pilot;
  Qwen2.5-VL-3B fails it only in scenario-excluded (0.00, Wilson upper 0.16, n = 20). Source: `score.md` of each
  report (VLM table).
- These frame-level checks score single frames. The solution decides over several frames, so a persistence filter
  could remove part of the P3 excess. That is a new question and needs its own pre-registration (new issue opened from
  #90); it is not tested here.
