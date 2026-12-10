# #142 results: latency-free comparison with a persistence filter

Date: 2026-12-10. Protocol: `eval/out/tests/142_prereg.md` (frozen in 0e5674e), amendments A0 and A1 in
`eval/out/tests/142_amendments.md` (both committed before the scoring they affect; no pass mark changed). Scores come
only from `eval/vision_compare/seq142/score_seq.py`, which feeds the frozen `eval/vision_compare/score.py` (unchanged).
`evaluate.py` was neither read nor run. Nothing in `solution/`, `solution_v*/`, `results.csv`, `REPORT.md` or the
frozen comparison files was changed. Freeze check: `grep -v '^#' eval/out/tests/PREREG_FROZEN_142.txt | sha256sum -c`
gives 11 OK.

**Bottom line.** With a 3-of-5 persistence filter and no latency gate, **no candidate PASSES.**
- **OneFormer COCO Swin-L is PROVISIONAL (P2 only).** It finds more obstacles (0.85 vs 0.68) without adding false
  detections beyond the margin (P3 holds narrowly: +0.24 person, +0.12 thing per 100 frames at 0-100 m). P2 rests on
  one test scene of bicycles that the pilot had already seen. Under the protocol, a P2-only pass is never a PASS.
- RT-DETR-R50 at 1280×736 and OWLv2 now meet the small-person mark (P1) but still fail P3. The filter reduces their
  added false detections but does not remove them.
- No VLM passes in the primary report. Qwen2-VL-2B with the person question (Q2) passes only in the secondary
  "include previous" report.

## 1. Run facts

- Data (amendment A1): 3,945 frames (RailGoerl24 3,794 at a step of 15 source frames, about 2 fps; OSDaR23 111 at
  10 Hz; 40 ride frames for latency only), 2,285 scored frames, 678 probes. The primary test set is the 858
  RailGoerl24 test frames that neither the pilot nor the first comparison had scored.
- **The RailGoerl24 sequences are not 5 fps** (prereg section 2): the raw data has one frame every 15 source frames.
  The 3-of-5 window therefore spans about 2-2.5 s, not 1 s.
- Every stage completed on every item (window completeness 2,285/2,285 for every frame model; 678/678 probes per
  VLM). Grounding DINO ran in fp32, the frozen fallback after the same fp16 error as in the first run.
- GPU: **3.19 h** of the 12 h budget (`142_gpu_log.md`). No stop fired. The server was left running.
- Pipeline checks: the regenerated frames are byte-identical to the cached frames, and the fresh baseline labels
  are identical to the cached labels on every frame checked.
- Reports: `eval/out/tests/142/<report>/score.md` and `seq142.json`, for k3n5 (verdict), k3n5_include_prev,
  k3n5_excl_pilot_scenes, k2n3 and k1n1. All nine reports and the logs are in `runs/tests/142/reports/` (main
  checkout, git-ignored, 1.1 MB). Raw outputs (3.5 GB) stay on the server in `~/vc142`.

## 2. Frame models: verdicts (k3n5, primary report)

Baseline = filtered Mask2Former: persons 14-30 px 0.56 (n = 408), obstacles 0.68 (n = 53), false detections at
0-100 m of 6.64 person and 34.50 thing per 100 frames (0 beyond 100 m). Marks: P1 ens ≥ 0.71 with CI low > 0;
P2 ens ≥ 0.83 with CI low > 0; P3 ens ≤ base + 0.5 in every band. "p" and "a" are the person and any/thing groups.

| candidate | P1 small persons | P2 obstacles | P3 at 0-100 m (ens/base, p; a) | verdict |
|---|---|---|---|---|
| RT-DETR-R50 640 | no: 0.71, CI +0.08..+0.25 (just below 0.71 unrounded) | no: 0.70 | no: 12.24/6.64; 37.88/34.50 | **FAIL** |
| RT-DETR-R50 1280×736 | **yes**: 0.75, CI +0.11..+0.31 | no: 0.74 | no: 10.84/6.64; 48.48/34.50 (and a 0.12 thing at 100-200 m) | **FAIL** |
| RT-DETR-R18 640 | no: 0.63 | no: 0.70 | no: 10.02/6.64; 37.65/34.50 | **FAIL** |
| RT-DETR-R18 1280×736 | no: 0.70 | no: 0.68 | no: 10.02/6.64; 41.96/34.50 | **FAIL** |
| OWLv2 (full run) | **yes**: 0.75, CI +0.10..+0.31 | no: 0.77 | no: 15.03/6.64; 45.45/34.50 | **FAIL** |
| Grounding DINO-T (fp32) | no: 0.58 | no: 0.77 | no: 6.64/6.64; 47.20/34.50 | **FAIL** |
| OneFormer COCO Swin-L | no: 0.65, CI +0.04..+0.17 | **yes**: 0.85, CI +0.06..+0.30, n = 53 | **yes**: 6.88/6.64; 34.62/34.50 | **PROVISIONAL (P2 only)** |
| Depth Anything V2-S | n/a | n/a: no τ_E met the fit rule, even on the finer 0.01 grid | (clear-probe false rate 0.00, n = 72, at no threshold) | **FAIL (not assessable)** |

- The RailGoerl24 obstacles are bicycles, a COCO class (frozen section 5.3 caveat). For OneFormer the cue is
  class-agnostic "thing" pixels, but the evidence is still one scene and one object type.
- Depth is "not assessable" again. Even at 1.00, more than 5 % of the fit clear probes had a standing fraction that
  high, so no threshold qualified.

## 3. VLMs (single-frame verifier; Q1 object, Q2 person; V2 over all test structure probes)

The primary report has no OSDaR23 test frames. V2 is therefore taken over all 23 test structure probes (frames
previously scored) and is 1.00 for every VLM and question [small n].

| VLM | Q1: V1 / V3 | Q2: V1 / V3 | verdict |
|---|---|---|---|
| SmolVLM-500M (full run this time) | 0.06 (upper 0.13) no / 0.25 no | 0.04 (upper 0.12) no / 0.31 no | **FAIL** |
| Qwen2.5-VL-3B (research licence) | 0.00 yes / 0.30 no | 0.01 yes / 0.57 no | **FAIL** |
| Qwen2-VL-2B (Apache) | 0.01 yes / 0.35 no | 0.06 (upper 0.13) no / **0.71 yes** | **FAIL** |

The closest is Qwen2-VL-2B Q2. It finds 71 % of hazard probes (mark 0.60), but at its fitted threshold it says "yes"
to 6 % of clear-track probes (4 of 72), with a Wilson upper bound of 0.13, above the 0.10 mark.

## 4. Secondary reports next to the verdict

| candidate | k3n5 primary | include previously scored | exclude pilot scenes | k2n3 (~1 s window) | k1n1 (no filter) |
|---|---|---|---|---|---|
| RT-DETR-R50 640 | FAIL | FAIL (P1 yes) | FAIL (P1 yes) | FAIL | FAIL |
| RT-DETR-R50 hi | FAIL (P1 yes) | FAIL (P1 yes) | FAIL (P1 yes) | FAIL (P1 yes) | FAIL (P1 yes) |
| RT-DETR-R18 640 | FAIL | FAIL | FAIL (P3 yes) | FAIL | FAIL |
| RT-DETR-R18 hi | FAIL | FAIL | FAIL (P1 yes) | FAIL | FAIL |
| OWLv2 | FAIL (P1 yes) | FAIL (P1 yes) | FAIL (P1 yes) | FAIL | FAIL |
| Grounding DINO-T | FAIL | FAIL | FAIL | FAIL | FAIL |
| OneFormer | **PROVISIONAL** | **PROVISIONAL** (P2 0.83 vs 0.66, n = 105) | FAIL (P2 n = 0; P3 yes) | **PROVISIONAL** | FAIL (P3: person +0.58) |
| Depth | FAIL (n/a) | FAIL (n/a) | FAIL | FAIL | FAIL |
| SmolVLM | FAIL | FAIL | FAIL [small n] | FAIL | FAIL |
| Qwen2.5-VL-3B | FAIL | FAIL | FAIL [small n] | FAIL | FAIL |
| Qwen2-VL-2B | FAIL | **PASS (Q2)**: V1 0.04 (upper 0.09, n = 132), V3 0.64 (n = 180) [mismatch: passes only here] | FAIL [small n] | FAIL | FAIL |

- **OneFormer's provisional result depends on the filter.** Without it (k1n1) the same model fails P3 by 0.08 per
  100 frames (person 9.67 vs 9.09). With 3-of-5 or 2-of-3 it holds P3. Without the previously scored and
  pilot-touched scenes there are no test obstacles at all (n = 0), so its P2 cannot be checked on data the pilot
  never saw.
- **Qwen2-VL-2B Q2 passes only when the previously scored test frames are added** (more clear probes, so the
  Wilson bound falls to 0.09). Under the protocol the primary report decides, so it is FAIL. Q2 is one of two
  pre-registered questions, which is a further reason not to over-read it. The VLMs are not filtered, so the k2n3
  and k1n1 columns repeat the primary VLM numbers.
- **What the filter does.** For the baseline, 3-of-5 cuts small-person recall from 0.68 to 0.56 and false
  detections at 0-100 m from 9.09 to 6.64 (person) and from 47.44 to 34.50 (thing), about 27 %. For RT-DETR-R50 hi
  the added person false detections fall from +6.4 to +4.2 per 100 frames, and the added thing false detections
  from +22.6 to +14.0. That is still far above the +0.5 margin.

## 5. Latency (reported, not a gate) and time to the first sustained detection

T4, batch 1, as frozen. Model alone p95: RT-DETR-R50 124 ms and R18 92 ms (every frame at 5 fps); depth 186 ms (every
frame); OneFormer 399 ms (every 2nd frame); OWLv2 495 ms and Grounding DINO 534 ms (every 3rd frame); VLMs per
probe and question 180 ms (Qwen2), 258 ms (Qwen2.5), 908 ms (SmolVLM), as asynchronous verifiers. Mask2Former
itself takes 322 ms p95 on the full frame (145 ms on the corridor crop).

Time to the first sustained detection, analytic (prereg section 8). Three hits are needed, so it is 2 frame periods
plus the model delay:
- on this data (Δt about 0.5-0.6 s, assumed): about 1.0-1.2 s + latency for every model;
- at 5 fps: RT-DETR 0.4 s + 0.12 s, about 0.5 s; OneFormer every 2nd frame, 0.8 s + 0.4 s, about 1.2 s; OWLv2 and
  Grounding DINO every 3rd frame, 1.2 s + 0.5 s, about 1.7 s.

At 80 km/h (22 m/s), 1.2 s is about 27 m of travel before a new object counts. This is arithmetic, not a measurement.

## 6. What this means

- For the owner's question (does accumulating over frames rescue a second model?): **only partly.** The filter
  removes about a quarter of the false detections for every model. That is enough to bring OneFormer, which was
  already close, under the margin, but not RT-DETR or OWLv2, which bring the small-person gain.
- OneFormer (PROVISIONAL) is the only candidate worth a follow-up. Per the frozen rule, a provisional result leads,
  if at all, to a separate newly pre-registered test with obstacles from a scene the pilot never saw (none exists in
  the current external data). It does not go into `solution/`. OneFormer also costs about 400 ms per frame on a T4
  (every 2nd frame at 5 fps).
- The submitted solution (v16) is unchanged.

## 7. Limits (honest reading)

- **~2 fps, not 5 fps.** The RailGoerl24 windows are 2.5× sparser than intended, so a 3-of-5 filter spans about
  2-2.5 s. k2n3 (about 1 s) gives the same verdicts. A true 5 fps test needs the full source videos, which are not on
  the server and were not downloaded.
- **Same scenarios as the first comparison.** Only the scored frames are new. The scene-level familiarity of every
  test scenario remains.
- **Obstacles: one test scene of bicycles** (n = 53 boxes, P2 clusters of 8 consecutive frames). This is weak
  evidence in any case, and the pilot had seen that scene.
- The consistency rule is in image space and the same for every model. Whether it breaks real tracks on a
  fast-moving train was not measured (hypothesis).
- The VLMs are not filtered, and their structure probes (V2) come only from previously scored OSDaR23 frames
  (n = 23).
- RailGoerl24 annotation is partial. An unannotated person counts as a false detection for every model alike.
- Causes are not traced. For example, that OneFormer's false detections persist less than RT-DETR's, or that
  OneFormer overlaps the baseline's blobs more, is a hypothesis.
- Dry-run deviation (A0, CA2): one baseline value on OSDaR23 test frames was seen before the run. Those frames are
  not in the primary report.
