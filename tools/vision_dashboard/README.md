# Vision-model comparison explorer

Local, static dashboard to browse every sample of the vision-model comparison (`eval/out/vision_compare_prereg.md`,
`eval/out/vision_compare_results.md`): the image with GT, every model's output, per-sample issue flags, and a summary
that is checked against the committed `score.md`. Exploration only: nothing here feeds the solution, and
`evaluate.py` is neither read nor used.

## Build and run

```
python tools/vision_dashboard/build_dashboard.py            # ~5 min score.py pass (cached afterwards) + ~5 min images
python -m http.server 8766                                  # from the repo root
# open http://localhost:8766/tools/vision_dashboard/
```

Or start the `vision-dashboard` entry of `.claude/launch.json`. Options: `--rescore` (redo the score.py pass, else
`runs/vision_dash/score_cache.pkl` is reused) and `--limit N` (debug: pictures for N images). Pictures that already
exist are not rewritten.

Needs Python 3.8+, numpy, opencv, pillow (the same as `score.py`). The build stops if less than 1 GB is free.
Output (all git-ignored, about 0.6 GB): `runs/vision_dash/data.json` (index), `samples/<id>.json` (raw outputs of one
sample, loaded on demand), `img/` (display JPEGs, 1280 px, q80), `thumb/` (256 px), `ovl/` (segmentation outlines,
palette PNG), `depth/` (colourised disparity, 640 px), `score_rerun/` (the score.md written by the same score.py run).

## Data sources

| what | from |
|---|---|
| images | members of `eval/vision_compare/dist/vision_compare_pkg.tar`, read on demand (the tar is never unpacked) |
| samples, split, pilot flags, dataset, scenario | `eval/vision_compare/manifest/images.json`, `probes.json`, `gt.json` (gt.json is local-only) |
| model outputs | `runs/vision_compare/out/*.jsonl`, `*.meta.json`, `*_lat.jsonl`, `oneformer/*.png`, `depth/*.png` |
| baseline (Mask2Former Vistas) | cached label PNGs named in `images.json` (`seg`) |
| hits, false detections, probe scores, thresholds | `eval/vision_compare/score.py`, imported and run unchanged |
| reference numbers | `eval/vision_compare/results/score.md` and `score.json` (primary report) |

`score.py` is not modified and not re-implemented: the build imports it, runs its `main()` on the local outputs into
`runs/vision_dash/score_rerun/`, and wraps `Report.run` only to keep the report object (per-GT-box hit scores,
corridor false-detection rows, probe scores, fitted thresholds). The build checks that this rerun's `score.md` is
byte-identical to the committed one, and shows the result on the Summary page.

## Views

- **Samples**: sortable table (click a header) or thumbnail grid. Columns: dataset, scenario, split (as in score.py's
  primary report: `test_pilot_seen` = test image excluded because the CPU pilot saw it), pilot (seen / scene), GT
  summary (P persons, O non-person hazards, truncated, probes), person size bins, flag chips, and one outcome cell per
  model. Filters: id search, dataset, scenario, split, size bin, flag type, model, outcome. Flag + model filters
  combine (e.g. "false detection on the clear corridor" for OWLv2 only).
- **Scene**: full image with toggled layers (GT, truncated GT, excuse boxes, structures, corridor with range marks,
  each detector's boxes above its fitted threshold or a custom score, score.py's counted false detections, Mask2Former
  and OneFormer class outlines, depth map, probe boxes with each VLM's q1 P(yes)). Wheel to zoom, drag to pan. The
  side panel lists metadata, flags with reasons, outcomes, every GT object's per-cue score, every probe's per-cue
  score and VLM answers (P(yes), yes/no mass, top token, latency), counted false detections, segmentation and depth
  summaries, and all raw detector boxes.
- **Summary**: fitted thresholds, person recall by size bin and dataset, corridor false detections per 100 frames,
  probe yes/hit rates, latency and stage coverage, for the fit or test split. Each number is re-aggregated in the
  browser from the per-sample records and compared with `score.md`; cells that differ are highlighted and show both
  values. A banner gives the count of compared and differing cells.

Outcome cells: `k/n` = GT persons (non-truncated) hit at the model's fitted person threshold (green all, amber some,
red none); `FDn` = corridor false detections plus clear-probe fires; VLMs: `H yes/total` on hazard probes and
`C yes/total` on clear probes (q1 at the fitted q1 threshold), red if any hazard is answered no or any clear yes;
`cut` = no output because the stage was truncated; `n/a` = no output for another reason (e.g. no baseline labels).

## Flag rules

Also shown in the page (Flags help). Thresholds are always the ones `score.py` fitted on the fit split.

| flag | rule |
|---|---|
| Baseline missed, candidate found | a non-truncated GT person missed by Mask2Former (person pixels on < 50 % of the box rows) and hit by the candidate at its person threshold (score.py box_match). One per (person, candidate); candidates = the 6 detector cues + OneFormer |
| Baseline found, all candidates missed | a GT person hit by the baseline and missed by every candidate that has an output for the image |
| False detection on the clear corridor (per model) | a score.py false-detection row: foot in the corridor, after NMS, >= 8 px, not excused, score >= the cue's threshold for its group; any range band |
| Fires on a clear-track probe (per model) | the cue's best "any" score in a clear / ride_clear probe region (score.py probe rule) >= its "any" threshold |
| VLM yes on a clear probe / no on a hazard probe (per VLM) | q1 P(yes) >= / < the fitted q1 threshold on a clear (ride_clear) / hazard (ride_hazard) probe |
| Models disagree | on one probe >= 2 voters say hazard and >= 2 say clear; voters: RT-DETR-R50, RT-DETR-R18 (default resolution only), OWLv2, GDINO, M2F, OneFormer ("any" at the fitted threshold) and the 3 VLMs (q1); depth has no threshold and does not vote |
| GT box < 14 px | a hazard-group GT object (person, vehicle, animal, object, train; truncated included) with h_px < 14 |
| GT box touches the border | a hazard-group GT box within 1 px of an image edge |
| Output missing (stage truncated) | no OWLv2 output (cut at 1292/1798 images) or no / partial SmolVLM answers (cut at 328/880 probes) |
| Pilot-touched | `pilot_seen` or `pilot_scene` in images.json |
| Fit split | image in the threshold-fitting split |
| Ride (in-sample) | frame of our own ride (hindsight labels, in-sample) |
| Possible label problem | GT box of zero/negative size, outside the image by > 1 px, h_px differing from the box height by > 1 px, or two objects with IoU >= 0.9 |

## Limitations

- The dashboard trusts score.py's matching; it does not judge whether a match is right. Flags are hints for
  inspection, not new metrics, and must not be used to change any frozen threshold or choice.
- Synthetic images have no GT and no probes; only raw outputs are shown.
- The depth layer is the raw relative disparity; the anomaly summary gives the score.py plane fit and the standing
  fraction per GT box / probe. score.py found no depth threshold that meets its fit rule, so depth has no hit/miss.
- Segmentation outlines use one colour per class group (person / other thing / rail) for both segmenters; turn on one
  at a time.
- GroundingDINO often merges phrases ("person child"); score.py groups labels by exact string, so such boxes count in
  the object-query group, not the person group. Shown as observed; nothing is re-scored.
- OWLv2 and SmolVLM were truncated; their numbers cover their subsets only.
- The summary checks the primary report only (pilot-seen test images excluded by image), not the two secondary
  reports in `results/include_pilot/` and `results/exclude_pilot_scenes/`.
