# #142: latency-free comparison with a persistence filter (pre-registration)

Status: FROZEN 2026-12-09, before any sequence manifest exists and before any model has run on it. SHA-256 of this
file and of every script are in `eval/out/tests/PREREG_FROZEN_142.txt`. Later changes are dated amendments in
section 12, written before any scoring they affect; pass marks are never changed. Nothing here touches `solution/`,
`solution_v*/`, `results.csv`, `REPORT.md` or the frozen comparison files listed in
`eval/vision_compare/PREREG_FROZEN.txt` (those are used unchanged). `evaluate.py` is neither read nor run.

## 1. Question

The frozen comparison (#121, `eval/out/vision_compare_prereg.md`, results in `eval/out/vision_compare_results.md`)
dropped every second vision model. With latency set aside (its section 8, post hoc), frame models still failed on P3:
they add false detections on clear track at 0-100 m. The owner's point (#90): latency is secondary and the brake
decision is accumulated over frames. **Question: if a detection must persist (k of n consecutive frames at a
consistent position), applied the same way to the current segmenter and to each candidate, does any candidate
OR-combined with the current segmenter find more small people or obstacles without adding false detections?** The
frozen result stands; this is a new test, not a re-tune of the old one.

## 2. A data fact that changes the issue's plan (found before freezing, from file listings only)

- The issue assumed the RailGoerl24 source videos are on the server and 5 fps frames can be cut from them. **They
  are not videos.** `~/ext/railgoerl24_raw/imgs/<date>/<scenario>.mp4/` are folders of JPEGs, one every **15 source
  frames**, each with an annotation XML (folder `annots/`). The archive's extraction log lists 36,803 files, the ones
  on disk. No frame between them was found on the server, and fetching the full videos would be a new download, which this test
  does not do.
- The source frame rate is not stated in the data. At 25-30 fps, a step of 15 frames is **0.5-0.6 s (about 2 fps)**,
  not 0.2 s. The densest sequence available is therefore 2.5× sparser in time than the issue's 5 fps.
- Decision (before any manifest): RailGoerl24 sequences use **every available frame, step 15** (twice as dense as the
  frozen comparison's step 30). The filter is defined in frames (k of n), so its window spans about 2-2.5 s here,
  not 1 s. This is stricter on moving objects and on sparse false alarms than the issue's 1 s window. The results
  must be read with this in mind (section 11).
- OSDaR23: the frozen comparison's 11 sequences are 10 consecutive frames at **10 Hz** (`t` steps of 0.1 s in
  `truth.json`). A step of 2 is exactly **5 fps**; every frame with a complete 5-frame window is scored (2-3 per
  sequence).
- A useful side effect: every RailGoerl24 frame at step 15 has its own annotation, so new scored frames carry ground
  truth.

## 3. Sequence manifest (rule fixed now; `eval/vision_compare/seq142/build_seq.py select`)

- Splits unchanged from the frozen protocol: RailGoerl24 `NSZ10_*` and `md5(scenario) % 2 == 0` are **fit**, the
  rest **test**; OSDaR23 sequences 1, 3, 7, 9, 15, 20 fit, 13, 14, 16, 18, 19 test. Stems and ids follow the frozen
  scheme (`rg_<scenario index>_<frame:08d>`, `os_<seq>_<frame>`), so overlap with earlier runs is checkable by id.
- Available RailGoerl24 frames: annotation XML whose image exists. Per scenario:
  - "Gegenstaende auf Gleis*" (objects on the track): one block of every available frame.
  - Other scenarios: `ceil(n / 32)` blocks of 8 consecutive available frames, block starts evenly spaced
    (`round(linspace(0, n - 8, B))`); scenarios with n < 5 are skipped; n < 8 gives one block of n frames.
  - A frame is **scored** if it and the 4 frames at exactly 15, 30, 45, 60 source frames before it are available
    (window of n = 5, oldest first). In an 8-frame block that is the last 4 frames.
- Expected size (from the XML counts; the build prints the actual numbers, which go into amendment 1): about 3,860
  RailGoerl24 frames (fit ~1,960, test ~1,900), ~2,290 scored; OSDaR23 110 frames, 23 scored; 40 ride frames only
  for the latency block of `run_models.py` (never scored).
- **Exclusions.** A test frame is "previously scored" if its id is in the frozen comparison's `images.json` (every
  external frame it scored) or carried a CPU-pilot probe (`runs/q_vision_pilot/probes.json`).
  - **Primary report: previously scored test frames are excluded.** Their windows may contain previously scored
    frames as earlier frames; outcomes are only counted on the scored frame.
  - Secondary "with": `--include-prev` (nothing excluded).
  - Tertiary: `--exclude-pilot-scenes` (also drops test frames of every scenario the pilot touched, as in the frozen
    protocol).
  - All frozen OSDaR23 test frames were scored by the first comparison, so the primary report has **no OSDaR23 test
    frames** (RailGoerl24 only). The VLM structure probes (V2) exist only there (section 7).
- Ground truth for scored frames: RailGoerl24 boxes from their own XML (scaled 2/3, truncation flag), Z and lateral
  position from the per-scenario ground geometry (`eval/external/railgoerl24/e2e.json`) and the corridor from the
  baseline's rail band, with the frozen `build_manifest.py` functions (`band`, `corr_at`, `window`, `make_probes`,
  same caps). OSDaR23 truth: the frozen `gt.json` entries, unchanged.
- Probes (VLMs, depth, detector probe rates): `make_probes` over the scored frames, frozen caps.
- The manifest's SHA-256 (`manifest/MANIFEST.sha256`) goes into amendment 1 before any candidate runs.

## 4. Models

- **Baseline:** Mask2Former Swin-L Mapillary Vistas, snapshot `4772b6bf101d91f2534c106dc524d906aeb3c68a`, run on
  every window frame by `tools/rails/segment_rails.py` (unchanged; the script that made the cached labels; fp16,
  704×1280 input) in `~/rail_explore/.venv` (torch 2.6.0+cu124, transformers 5.26.0; `pip freeze` saved), offline
  from the default HF cache. Fresh labels for every frame, so all windows use one pipeline.
- **All 11 candidates kept** (owner: no model is dropped for latency): RT-DETR-R50 at 640 and 1280×736, RT-DETR-R18
  at 640 and 1280×736, OWLv2 (run fully, no truncation planned), Grounding DINO-T, OneFormer COCO Swin-L, Depth
  Anything V2-S, SmolVLM-500M, Qwen2.5-VL-3B, Qwen2-VL-2B. Exact ids, revisions, inputs and prompts are those of the
  frozen `eval/vision_compare/server/run_models.py`, run **unchanged** in `~/vision_compare/.venv` with its model
  cache. (11 = 8 frame cues + 3 VLMs, counting the two RT-DETR resolutions per backbone as separate cues.)
- Stage caps (seconds, about 2× the expected time; frozen priority order): rtdetr 1800, rtdetr18 1500, depth 2400,
  owlv2 5400, vlm_smol 3600, vlm_qwen25 1800, oneformer 4500, gdino 6000, vlm_qwen2 1500. Images run in block-hash
  order, so a cut stage keeps whole blocks. A cut stage may be resumed (the frozen script skips finished items) if
  budget remains; otherwise it is scored on the scored frames whose whole window has outputs, and the count is shown.

## 5. Persistence filter (k = 3, n = 5; fixed now)

Applied identically to the baseline and to every frame model, on every available frame of the sequence (all models
see every frame here; latency only labels how they would run, section 8).

- **Consistent position** of box b (scored frame) and b' (j frames earlier): heights within a factor 2, and the
  foot points (bottom centre) within `0.25·(w + w') + 4·j` px horizontally and `0.25·(h + h') + 4·j` px vertically.
  Image-space, scale-aware, with 4 px per frame of gap for ego and object motion.
- **Detectors** (per output list: `dets`, `dets_hi`): a detection keeps the score
  `min(s, 2nd largest over j = 1..4 of the best same-family score at a consistent position in frame t - j)`
  (family: person/child vs all other labels; 0 where nothing matches). So it survives a threshold T only if it is
  ≥ T now **and** in at least 2 of the 4 earlier frames (3 of 5). Filtered scores below the raw floor 0.05 are
  dropped. Thresholds are then fitted on the filtered scores (section 6).
- **Segmenters** (Mask2Former baseline, OneFormer): 8-connected blobs of the person mask and of the thing mask in the
  scored frame are kept if at least 2 of the 4 earlier frames have a blob of the same mask at a consistent position.
  Dropped person pixels inside a kept thing blob become a non-person thing (Vistas 59, COCO 1); other dropped pixels
  become background (Vistas 29 Terrain, COCO 126 dirt). The filtered label map then goes through the frozen rules
  (hit = class pixels on ≥ 50 % of box rows; blobs for false detections).
- **Depth**: the standing fraction of a box (frozen definition, each frame's own ground-plane fit on the raw baseline
  rail pixels) becomes `min(sf_t, 2nd largest of sf_(t-j) at the same image box)`, i.e. the same position relative
  to the train.
- **VLMs**: not filtered. They verify a candidate box on the scored frame (issue item 5), so they are run once per
  probe of the scored frames.
- Secondary filters on the same frames, reported but never deciding: k = 2 of n = 3 (about the issue's 1 s window
  at this frame rate) and k = 1 of n = 1 (no filter, the reference that shows what the filter changes).

## 6. Metrics and thresholds (frozen scorer, imported unchanged)

- `eval/vision_compare/seq142/score_seq.py` builds the per-frame evidence with the filter and hands it to the frozen
  `eval/vision_compare/score.py` (`Report`: same metrics 1-8, same tables). Changes in this test only:
  - P2 bootstrap clusters are runs of 8 consecutive scored frames within a block (OSDaR23: the sequence), instead of
    single frames, because neighbouring frames 0.5 s apart are not independent. P1 clusters stay scenarios.
  - Depth τ_E and VLM thresholds: the frozen rule (lowest value with false rate ≤ 0.05 on fit clear probes) on a
    finer grid {0.01, 0.02, …, 1.00} (issue item 4: give depth a chance to have a τ_E). If none qualifies, depth is
    "not assessable" again.
  - Detector thresholds: frozen rule and grid (lowest of {0.05, …, 0.95} whose filtered fit false-detection rate is
    ≤ the filtered baseline's + 0.5 per 100 frames in each band below 400 m).
- All thresholds are fitted on **fit** frames only and applied unchanged to test.

## 7. Pass marks (held-out test, primary report; absolute margins as frozen)

Frame models (OR-ensemble "ens" with the filtered baseline):
- **P1 small persons**: RailGoerl24 test persons 14-30 px: n ≥ 30, ens ≥ base + 0.15, and lower bound of the
  paired cluster bootstrap (scenarios, 2000 resamples, seed 0) of ens − base > 0.
- **P2 obstacles** on the corridor: n ≥ 30, ens ≥ 0.50, ens ≥ base + 0.15, bootstrap lower bound > 0 (clusters as
  in section 6). The only test obstacle scenario is "Gegenstaende auf Gleis2" (bicycles, a COCO class; the frozen
  section 5.3 caveat applies). A pass on P2 alone is **PROVISIONAL**, never PASS.
- **P3 false detections**: ens ≤ base + 0.5 per 100 frames in each band 0-100, 100-200, 200-400 m, for each group
  with a threshold. Depth: false rate on test clear probes with Wilson upper bound ≤ 0.10.
- **Verdict**: PASS = (P1 or P2) and P3 (P1 holding); PROVISIONAL = P2 and P3 without P1; otherwise FAIL.
- **No latency mark** (P4 and V4 dropped as gates; reported).
- Baseline values (filtered Mask2Former on the primary test frames) are computed after the baseline run and before
  any candidate output exists, and recorded in amendment 1. They are inputs to the rule above, not new marks.

VLMs, per question, Q1 (object on the track) and Q2 (person), as pre-registered alternatives, each with its own fit
threshold:
- V1 clear-probe false-yes ≤ 0.05 with Wilson upper ≤ 0.10; V3 hazard-probe yes-rate ≥ 0.60;
- V2 structures answered "no" ≥ 0.90. All structure probes are on OSDaR23 test frames, which the primary report
  excludes, so V2 is taken over all test structure probes (previously scored included) and labelled so.
- PASS for a VLM = V1 and V2 and V3 for Q1 or for Q2 (the question is named). Two alternatives are tested, so a
  pass on one is read with that in mind.

Small-n rules as frozen: cells with n < 30 are marked and no gain is claimed there.

## 8. Reported, not gated

- Latency from the frozen latency block (40 ride frames, T4, `cuda.synchronize`): model alone median/p95 and with
  the Mask2Former crop. Label per model: every frame if p95 ≤ 200 ms, else every k-th frame with
  k = ceil(p95 / 200 ms); VLMs as asynchronous verifiers with their median delay per probe and question.
- **Time to first sustained detection**: the filter needs k = 3 hits, so at least (k − 1) frame periods pass before
  a new object counts, plus the model's delay. Reported per model as 2·Δt + latency at this data's Δt (0.5-0.6 s,
  assumed) and at 5 fps (Δt = 0.2 s, or k·0.2 s per run for slower models). The empirical cost of the filter is
  shown by the k1n1 vs k3n5 recall of the baseline and of each ensemble.

## 9. Compute, disk, stopping

- Hard budget 12 GPU h for this test; the driver stops starting new stages at 11 h of logged GPU stage time. Stage
  start, end and seconds go to `~/vc142/gpu_stages.txt`, copied into `eval/out/tests/142_gpu_log.md`.
- Expected: baseline ~0.7 h, frame models ~2.4 h, VLMs ~0.7 h; about 4 h in all.
- Disk floor: at least 15 GB free on the server; a stage refuses to start below it. One GPU job at a time: a stage
  refuses to start if another process is on the GPU. The server is never shut down.
- Outputs stay on the server (`~/vc142`). Only reports (`score.md`, `score.json`, `seq142.json`, logs) are copied
  back to `runs/tests/142/` in the main checkout.

## 10. Procedure (commands)

Local (repo root of the worktree; MAIN = the main checkout with the git-ignored data):
```
python eval/vision_compare/seq142/package142.py "$MAIN" <scratch>/pkg142.tar
scp -i "$SSH_KEY" <scratch>/pkg142.tar ubuntu@$IP:/tmp/
```
Server:
```
mkdir -p ~/vc142/pkg && tar xf /tmp/pkg142.tar -C ~/vc142/pkg && rm /tmp/pkg142.tar
nohup bash ~/vc142/pkg/code/eval/vision_compare/seq142/run_142.sh A > ~/vc142/run_A.log 2>&1 < /dev/null &
# amendment 1 (manifest hash, counts, filtered baseline values) is committed and pushed here
nohup bash ~/vc142/pkg/code/eval/vision_compare/seq142/run_142.sh B > ~/vc142/run_B.log 2>&1 < /dev/null &
```
Part B ends with nine reports: k3n5 / k2n3 / k1n1, each primary, include-previous and exclude-pilot-scenes. The
verdict is **k3n5 primary**; the others are context.

Dry run (2026-12-09, before freezing; not test data): `score_seq.py` ran end to end on the OSDaR23 sequences with
fake candidate outputs and the cached baseline labels (k3n5 and k1n1). The filtered tables differed from the
unfiltered ones as expected (random flickering boxes removed). `build_seq.py` cannot run locally (the raw RailGoerl24
folders are only on the server), so its first run is the real build.

## 11. Known limits, stated in advance

- RailGoerl24 windows are ~2 fps, not 5 fps (section 2). A 3-of-5 filter over ~2-2.5 s removes more than it would
  at 5 fps, for real objects that move as well as for false alarms. k2n3 shows a ~1-1.2 s window.
- Same scenarios as the first comparison (scenario-level split reused); only the scored frames are new. The first
  comparison saw results from every test scenario. That is why the primary report excludes previously scored
  frames, but scene-level familiarity remains.
- Obstacles: one test scene of bicycles. Detector P2 measures "finds bicycles".
- The consistency rule is in image space; with a fast-moving train it may break a real track. It is the same for
  every model.
- VLMs are not filtered (section 5). RailGoerl24 annotation is partial: an unannotated person counts as a false
  detection for every model alike.
- Any cause given for a result is a hypothesis unless traced.

## 12. Amendments

(none yet)
