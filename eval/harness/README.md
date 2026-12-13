# Evaluation harness (step 1)

Answers one question per variant: **from how far away is each thing found, and how much false alarm does that cost?**
It never reads `evaluate.py`, creates no scenes and changes no solution.

## Run it
Python with `numpy`, `opencv-python-headless`, `pillow`. The recordings and stored masks are not in git; say where they are:

| step | command | time (8 cores) |
|---|---|---|
| 1 list the recordings | `PK=... TEST=... RG=... RGSEG=... RGTRUTH=... python prepare.py` | seconds |
| 2 run a variant | `python run.py --variant v29` (first time 5 min, from cache 1 s) | see below |
| 2b compare a new one with the baseline | `python run.py --variant NEW --search from_baseline` | shorter |
| 2c or: exact, for variants that are cheap per picture | `python run.py --variant NEW --whole` | 1-2 min |
| 3 metrics and `table.csv` | `python score.py v29 v16` | seconds |
| 4 milliseconds per stage, real network | `python latency.py --variant v29 --machine t4` | 1-5 min |
| 5 check against every picture | `python run.py --variant v29 --dense`, then `python validate.py v29` | 2 min |
| warm-up study | `python warmup.py --variant v29` | 20 min |
| freeze, pictures | `python freeze.py v29 COMMIT`, `python picture.py grid v29 OUT.png` | seconds |

Set `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1` for step 2. `HARNESS_DATA` moves the data folder (default `data/`).

## Add a variant = add one file
`variants/NAME.py` with a class `Variant`. For a `solution_xx` folder see `v29.py` (folder, switches, what counts as which stage). For anything else write
`start`, `on_ins`, `on_radar`, `warm`, `frame` as described in `variants/base.py`. `frame` returns rows and milliseconds per stage.

## How it searches
1. Places are spaced by size in the picture: at least 20 % more pixels per step, at most 8 places from first sight to 40 m. A long approach therefore has wider steps.
2. At each place 4 pictures in a row. **Found = an alarm (30 % or more) on the object in at least 3 of the 4.** With 4 pictures the rule is used literally.
3. Two random nearer places (fixed seed) must also be found. The distance is the farthest place from which ALL nearer sampled places are found.
4. The gap between the last miss and the first lasting hit is halved three times, again if a check moved it. The answer is that last gap; nothing finer is claimed.
5. A new variant (`from_baseline`) is tested on the baseline's own pictures from its distance outwards, on its two random places and on one nearer place. If it is worse, the nearer ones too.

All radar and INS messages since the start are always fed. Before each burst come **80 pictures (16 s) of warm-up**; 30-40 pictures are not enough, see below.

## Truth
* On the object = within 5 m or 3 %, the assignment's rule.
* Objects pasted into scenes A-J stand on the rail-top plane and look 4 % too far. A distance read from the picture is compared with where the object *appears*, a radar distance with where it is. Checked per type: all are affected except the beams, which
  really lie on the rails; T1-T6 were pasted on the right plane. The baseline places beams about 4 % too far itself, and that is counted as its error.
* First sight = 8 pixels high; for things wider than twice their height (beam, branch, gate, lying person) the side of a square of the same area.
* Stretches where nearer pasted objects cover at least half of it are `blocked` and not used (`F_block_dusk`).
* The ride's two persons and the tripod are real objects in every package made from the ride: never a false alarm.
* RailGoerl24 has nominal distances only, so size is the axis; `table.csv` gives them as metres of our lens (same pixels). Three recordings show a person walking towards the standing train. They are played as a drive: 1.5-1.75 m per picture, which at 5 pictures per second is our speed.
  Their horizon is fitted from the person boxes.

## Splits (`subset.json`)
* `tune`: 15 sequences. Thresholds may be set here. Scenes A, C, G, H, I and outside recordings on which the blob rules were set.
* `heldout_reused`: 6 sequences from scenes B, E, F, J. Not for tuning from now on, but earlier work has seen them, and they share the ride's background.
* `heldout_clean`: 9 sequences. T1-T6 (scored once, for v26d) and three RailGoerl24 walks that were never opened while the rules of v16 and v29 were set.
* `ride`: report only.

OSDaR23 is not used: ten pictures per clip are shorter than any warm-up, and no clip has a person or thing on our own track over several distances.

## Cache
`data/packages/` recordings and truth, `data/cache/<kind>/<key>.json` results. Rows: `rows/<variant>-<hash of code and switches>/<package>/<first>_<count>_w<warm-up>.json`, so changed code never reads old results.
Masks are the stored PNGs of the same network. For slow new parts use `common.memo(kind, key, fn)` with kind `masks`, `blobs`, `crops` or `embeddings`; the baseline's blobs depend on its memory, so they are cached only as part of the rows.

## Is the quick search right?
See `out/validation.json` and `RESULTS.md`. **For v16 and v29 the quick search is slower than playing everything** (they cost little once the masks are stored, and 80 pictures of warm-up for a burst of 4 is expensive). Use `--whole` for such variants.
The bursts pay off when a variant has a slow part that needs no memory and can be skipped in `warm`.

## Step 2: real judging set
`HARNESS_SET=real` switches every script to `real.json` (built by `prepare_real.py`), results to `data/results_real/`, the table to `table_real.csv`.
Step variants: `variants/v29_s0.py` ... `v29_s6.py`, `v29_s23.py`, built from `variants/compose.py` with `track.py`, `forks.py`, `n9.py`, `naming.py`.
Image models: `segmenters.py NAME data/masks PACKAGES...` on the T4. Naming benchmark: `bench_naming.py`. Keep-or-drop sheet: `compare.py A B`; step pictures: `picture.py pair A B OUT ids`.

Step 4: `switch_eval.py` (switch recognition against `switch_labels.json`, made with `sheet.py`), `switch_picture.py`, `branch_picture.py`; options `variants/branch.py` (B) and `variants/option_a.py` (A); cheaper naming = `naming.py` fast path (`v29_s5f`).

Step 5: live entry point `live/perception_s5f.py` (for inject.py); switch veto `variants/veto.py` (`v29_s5cm` kept), pictures `veto_picture.py`.

Step 6: final configuration `variants/v29_s6x.py` (live entry `live/perception_s6x.py`).

Step 7 (calibration set, highlight styles, clear-track subtraction, new confidence):
* `calib_set.py OUT` (T4): real crops by size with cached CLIP embeddings of 4 styles. Needs `RGTRUTH`, `OSDAR` like `bench_naming.py`.
* `calib_eval.py OUT [DEV|HELD]` (`MEM=same|loo`): styles, unusual score, residual naming on the cached crops.
* `calib_llr.py OUT plain out/llr_plain.json`: size-binned LLR tables and the class-confidence reliability.
* Variants `v29_s7*` (styles and early averaging in `variants/naming.py`, memory `cmem=`, confidence `variants/conf7.py`). Live entry `live/perception_s7.py` (`S7_VARIANT`, side file `LIVE_SIDE` with class confidence and milliseconds per stage).

Step 8 (fair re-test of the highlight and of the clear-track baseline; all switches default off, v29_s7k's rows unchanged):
* Geometry from the rail mask: `variants/region.py` (our band, gauge check, regions, branch rail, references); crops and CLIP passes:
  `variants/highlight.py` (ring, dim / blur, context, long / straightened crops, tiles, masked class-token attention, encoder registry
  for a mask-input model). Unit test on ride frames: `python test_region.py RIDE_DIR MASK_DIR OUT.jpg` (no model).
* `calib8_clean.py DIR` (how many step-7 negatives are off the track), `calib8_set.py DIR` + `calib8_long.py DIR` (the clean set, T4),
  `calib8_eval.py DIR` (`BANK=same|loo`), `calib8_llr.py DIR OUT.json [VIEW] [U]` (LLR tables), `calib8_picture.py DIR OUT.png`.
* `scan8.py` (band scan with the nearest-neighbour bank), `head8.py` (logistic head on frozen embeddings, leave one recording out),
  `hole8.py VARIANT` (how often a thing has a hole row, by size), `names8.py PACKAGE VARIANT...` (row names).
* Variants `v29_s8*` (`naming=dict(..., hl=..., base=..., head=...)`); kept: `v29_s8r`, live entry `live/perception_s8.py`; server run: `SERVER=user@host SSH_KEY=path bash step8_run.sh`.
* Studies of a marker without hole or radar: `rba8.py` (score from the Mask2Former outputs), `dino8.py` (DINOv2 patch anomaly on our band, `SCORE=un` for the segmenter's score), `dump8.py` (the crops that name the rows in the system).
* `rect8.py` (rectified track strip: continuity along the rail and a memory of clear strips as the expected layer; detector table), `prompts8.py` + `variants/words8.py` (person variants and an infrastructure answer for CLIP's name; `v29_s8q`).

Step 9 (the workers' classification distance; second look; track layer study):
* Headline metric: `ride_person_metric.py VARIANT... [NAME=ride.csv]` (lasting rule with `GAP`, fixed false-alarm point, curve, `VARIANT@L`), `ride_person_cues.py` (where each cue first says 'person'), `step9_table.py` (headline, switches, DEV in one line per version), `ride_person_picture.py OUT.jpg "640,600,..." VARIANT...`.
* Quick evaluator: `quick9.py VARIANT...` (the ride only, from stored masks and the content cache `data/cache/quick9` of far-crop outputs and CLIP embeddings; `QJOBS`, `QFORCE=1` to play again, `QSAVE=1` to overwrite rows). Fill the cache once on the GPU with a variant that uses the far crop and CLIP, then copy it.
* Variants `v29_s9*`: `masks='own'` (the solution's whole-frame masks in `data/masks/own`), `env V25_CROP=1` (far crop, segmented live), `far_excl='median' | 'oracle'` + `far_hold` (`variants/order9.py`), `person9` (`variants/person9.py`), `vest9` (`variants/vest9.py`), `mask_lag`, `far_prev`. Kept candidate: `v29_s9ogbh`.
* `bench9.py` (what one T4 overlaps), `latency.py` (now also for `masks='own'`), `layer9.py OUT PACKAGE[:START]...`, `--table`, `--picture` (track layer study).

Step 10 (branch exp/switch-class; the 'switch' class for radar echoes):
* `variants/switch10.py` (in-line object test, switch map from the rail mask, the rule), rows `v29_s10`, `v29_s10f` (foot test only), `v29_s10m` (mask only), `v29_s10d` (logs only).
* Without a GPU: `variants/cache10.py` + `SW_CACHE=dir [SW_REF=quick9 store] python step10_play.py VARIANT ride` (`SW_CHUNK=k/n` fills the far-crop store in n processes).
* `step10_table.py VARIANT...` (switch figures of the ride), `switch10_eval.py DEV|HELD` (recogniser against `switch_labels.json`), `switch10_picture.py OUT.jpg`; `FIXBY=sec` in `ride_person_metric.py`.
* Second round: `step10_board.py VARIANT...` (strict lasting rule, 0.5 x / 1 x / 2 x; `ALL=1` every picture), rows `v29_s10b`, `v29_s10bh` (candidate + switch class), `v29_s10bs`, `v29_s10bha`; settings by environment (`SW_ROWM`, `SW_OBJWIN`, `SW_ECHO`, `SW_BODY`, `SW_ZOOM`); `switch10_picture.py OUT.jpg BASE=v29_s9ogbh NEW=v29_s10bh`.

Step 11 (where the gain comes from; transfer check):
* `explain11.py one NAME BASE [OVERRIDE...]` / `batch LIST.json` / `table` / `report`: one ride run of a variant with overrides (`E.` environment, `V.` variant attribute, `M.` constant of a module in variants/, `S.` constant of a solution module, `T.` far-crop table), played with the disk memo of `variants/cache10.py`; `lists ladder|sweep` writes the run lists of RESULTS.md 11.1 / 11.3. `explain11_picture.py OUT.jpg`.
* `simx.py measure | calib | build | seg | count`: far versions of RailGoerl24 recordings as packages (`x_<recording>_A` real size, `_B` downscaled; `~g` with an extra echo, `~n` without radar), with a SIMULATED radar from the ride's measured statistics (`out/step11/sim_model.json`); switch places by eye in `switch_x.json`.
* `quickx.py VARIANT... [split=DEV|HELD] [pk=...]`, or `from quickx import table, summary`: the transfer check (per thing: lasting classification and detection distance in our-lens metres, false names, things lost). Needs `HARNESS_DATA` (packages, `masks/own`, `simx/`), `SW_CACHE` (far-crop and CLIP store; `SW_CACHE_RO` = a second, read-only store), `X11_OUT`.
* `variants/v29_s11p.py`: v29_s10bh without the foot offset measured on the workers. Switches: `SW_ANY=1` (any-object pieces instead of person pieces), `SW_OFFM`.
* Board: `runs/harness/TRANSFER.md`.
* After the transfer check: `variants/order11.py` (ownership of a far-crop body in metres; `far_excl='metres'`), rows `v29_s11q` (far crop + ownership in metres: the surviving version), `v29_s11m` (+ hold), `v29_s11n` (order rule without its exclusion test), `v29_s11s` (`SW_STRICT=1`), `v29_s11a` (any-object bodies, class-free name); `quickx.py ladder pk=... [rungs=...]`; `transfer_picture.py OUT.jpg`; live entry `live/perception_s10.py` (`S10_VARIANT`).

Step 16 (branch exp/dino-detector; a class-agnostic DINO detector on the straightened track, its region as the ring for CLIP, other namers):
* `variants/dino16.py`: strip, DINOv2 ViT-S/14 or DINOv3 ViT-S/16 (`D16_MODEL=v2|v3`; v3 is read from a local folder `D16_V3`), continuity anomaly, place mean,
  running level, regions, tracks in track coordinates, ellipse, k-NN store, evidence term, and `install()` = the branch on a v29-family variant.
  Rows: `variants/v29_s16.py` (core v29_s9og + the branch with DINOv3), `variants/v29_s16v2.py` (DINOv2). Settings by environment (`D16_ZT`, `D16_HITS`, ...).
* `dino16.py feat | table | emb | store | llr | names | knn | tiles | system | timing | picture` (see its head): anomaly maps on the GPU, detector table and false
  regions, region embeddings, the store and the evidence fit (`out/step16/store_v2.npz`, `store_v3.npz`, `llr_dino16.json`, `llr_dino16_v3.json`), CLIP names with
  plain crop / ring from the region / ring from the label, the k-NN namer, step 15's tile pieces through the same second stage, the rows of `quickx.py` runs
  per thing and per source, milliseconds per stage.
* `dinotxt16.py run | table | picture`: dino.txt (DINOv2 ViT-L/14 + text tower from the official facebookresearch/dinov2 torch.hub entry; `TORCH_HOME` = the folder
  that holds it; its tokenizer needs `ftfy`) as a namer beside CLIP and the k-NN.
* Needs `HARNESS_DATA` with the far packages of `simx.py`, their pictures and `masks/own`; `SW_CACHE` / `SW_CACHE_RO` and `X11_OUT` for the system runs as in step 11.

Step 17 (half done; dino.txt as the namer in the system): `variants/dinotxt17.py` (the wrapper: class word only), rows `variants/v29_s17n.py` (core + dino.txt names)
and `variants/v29_s17k.py` (v29_s16 + dino.txt names); `dinotxt16.py roll | two` (smoothed log-odds per track; the name in two steps). They need
`TORCH_HOME=<folder with the dino.txt hub checkpoint>` and `ftfy` on the python path; one process per GPU (868 M parameters, fp16).

Night 2 (branch exp/eval30; the 30-minute evaluation of one version):
* `eval30.py VERSION [--out DIR] [--jobs 4] [--ride-only] [--no-latency] [--held] [--score-only] [--rows DIR] [--latency-json FILE] [--csv results.csv]`: plays the ride and a
  fixed DEV subset of the far packages (25; `EXT` in the file) with the stored masks and the memo of `variants/cache10.py`, and writes `DIR/eval30.json`, `DIR/ERRORS.md`
  (findings ranked blocker / major / minor, then A ride, B cleanliness of the output, C several objects, D external transfer, E rule checks, F latency), `DIR/errors.jpg`
  (the worst cases drawn on the frames) and `DIR/latency.jpg` (stage graph, where a GPU is present). Rows are kept per version key in `E30_STORE` (default `X11_OUT/e30`),
  so a second call only scores. Needs `HARNESS_DATA`, `SW_CACHE`, `SW_CACHE_RO` (several read-only stores, ':' separated), `X11_OUT`.
  `--held` reads the HELD subset instead (final candidates only, once). `--rows DIR` scores a stored rows folder as it is; `E30_HARNESS=<eval/harness of another clone>`
  judges that clone's variants without writing into it; `--csv` scores an inject.py `results.csv` of the ride (ride sections only); `--latency-json` reports a latency
  measured on the GPU machine (`eval30.py --latency VERSION DIR`) for rows played elsewhere.
  What its checks are and where they differ from the earlier scripts (full false-alarm count beside the board's rule, 'lost within 200 m' from the first alarm inside
  200 m, places shared between recordings and the store's leave-out rule, the model a run loaded, truth that jumps, unlabelled things): the head of the file and section D / E of any `ERRORS.md`.
* `board2.py RUNS_DIR [ORDER...]`: `RUNS_DIR/BOARD2.md`, one line per run folder from the `eval30.json` files (verdicts in `RUNS_DIR/verdicts.json`).
* `compare30.py OUT.jpg NAME=ROWS_DIR ... [sit=...] [scale=]`: the same pictures under several versions. `analysis30.py RUNS_DIR VERSION...`: the comparison table (markdown).
