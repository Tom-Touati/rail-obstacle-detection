# What is on the track ahead: every radar echo reported, the camera names it (draft, version v38e)

*Draft of 13 Dec 2026. The red block in section 3 is the one part the author still has to fill in.*

## 1. How the problem was broken down, and why in that order

1. **Where the train is, where the camera looks.** Odometer from the INS; camera calibrated from the ride itself (focal length x height, horizon row, roll, 150-200 ms lag).
2. **Radar echoes as places on the line.** Range only, but from 1.2 km: the earliest report, so the backbone. **One track per echo, one row per track, an id that never changes.**
3. **Camera evidence at each place.** Mask2Former on the whole frame (rail band, persons, other pieces); a 4x zoomed pass at echoes 200-700 m ahead; two camera-only detectors (DINOv3 strip along the rails, gaps in the rail band).
4. **Who owns a body.** Bodies are assigned to nearby echoes jointly, with one row offset per picture, and count with their probability.
5. **Class and confidence.** Confidence answers "is something on the rail here", the class word "what". A name never lowers an alarm.
6. **Switches.** A switch reflects like an obstacle; the last step finds switches on the line, for the class word only.

![f1](report_figs/fig1_pipeline_timeline_v38e.png)
*Figure 1. The steps, and the ride as places on the line: the five echoes with class word and confidence, the switches by eye and as detected.*

## 2. Choices that matter, and why

- **Echo-first.** A confirmed echo is an `object` at 0.20, and at 0.40 (alarm line 0.30) after four more reports, about 3 s. The camera resolves a flat thing only from 60-90 m.
- **Safety over a clean name.** An echo the radar still reports is never explained away or lowered by "the camera looked and saw nothing": no camera stage sees a thin branch lying on a turnout (measured outside). Price: an empty switch's echo alarms until it is passed (ride: 101 s) and is never called `switch`.
- **The class word carries the doubt.** `object` -> `object at switch` -> `person` / a thing's name; the word never steps back. An echo that owns a body is `person` even at a switch: the two workers stand on a turnout.
- **Where a switch is.** The earlier map of rail-band wedges (a tag; its window was set with the ride in view) and a span detector: the median width of our rail band per 5 m of line, 10 % over the recording's own nominal; where two tracks share one band, the jump is where they part and the taper leads to the blade tips.
- **Far-crop person level from outside data** (0.025 beyond 400 m). A ride-fitted level named the far worker 68 m earlier but passed 16 % of person-free external crops.
- **Names.** `person` from the segmenter's label and the far crop (2 s mean, on 0.6, off 0.3); other names from dino.txt prompts and a k-NN store of external regions only.
- **Smoothing.** At most +0.6 / -0.12 log-odds per picture (0.5 -> 0.27 takes 1.7 s); `person` needs about 1 s. No-step-back costs no delay, but a wrong final word stays.

Prepared artefacts (what, from which data, how): `solution/README.md`.

## 3. Output of `evaluate.py`

Run once on this `results.csv` (13 Dec 2026), output unchanged:

```
run record: 2529 rows, solution perception.py sha256 2572e851e746...
rows: 2529; match gate max(5 m, 3% of true range); true range = horizontal distance from the GNSS antenna

=== person_far
  [any class]
    first reported at      : 946.6 m
    continuous to the end  : from 946.6 m
    longest continuous     : 946.6 m -> 38.2 m  (gaps <= 1 s)
    frames covered         : 81.7%   by band: 0-100 m 100%, 100-200 m 100%, 200-400 m 100%, 400-700 m 100%, 700+ m 51%
    wrong pairing rows     : 0   identity switches: 0   duplicate frames: 0   objects: 1
    range error (range_m - true), median / 90th pct of |error|, frames:
         0-100 m:   -1.17 m /   1.19 m   (90)
       100-200 m:   -1.16 m /   1.17 m   (74)
       200-400 m:   -1.16 m /   1.28 m   (145)
       400-700 m:   -1.02 m /   1.26 m   (180)
          700+ m:   -1.25 m /   1.34 m   (147)
  [as person]
    first reported at      : 385.5 m
    continuous to the end  : from 385.5 m
    longest continuous     : 385.5 m -> 38.2 m  (gaps <= 1 s)
    frames covered         : 38.3%   by band: 0-100 m 100%, 100-200 m 100%, 200-400 m 92%, 400-700 m 0%, 700+ m 0%
    wrong pairing rows     : 0   identity switches: 0   duplicate frames: 0   objects: 1
    range error (range_m - true), median / 90th pct of |error|, frames:
         0-100 m:   -1.17 m /   1.19 m   (90)
       100-200 m:   -1.16 m /   1.17 m   (74)
       200-400 m:   -1.16 m /   1.28 m   (134)

=== person_close
  [any class]
    first reported at      : 802.0 m
    continuous to the end  : from 802.0 m
    longest continuous     : 802.0 m -> 13.0 m  (gaps <= 1 s)
    frames covered         : 72.6%   by band: 0-100 m 100%, 100-200 m 100%, 200-400 m 100%, 400-700 m 100%, 700+ m 22%
    wrong pairing rows     : 0   identity switches: 0   duplicate frames: 0   objects: 1
    range error (range_m - true), median / 90th pct of |error|, frames:
         0-100 m:   -0.48 m /   0.51 m   (109)
       100-200 m:   -0.44 m /   0.47 m   (71)
       200-400 m:   -0.55 m /   0.62 m   (145)
       400-700 m:   -0.33 m /   0.40 m   (179)
          700+ m:   -0.34 m /   0.50 m   (61)
  [as person]
    first reported at      : 452.2 m
    continuous to the end  : from 452.2 m
    longest continuous     : 452.2 m -> 13.0 m  (gaps <= 1 s)
    frames covered         : 45.9%   by band: 0-100 m 100%, 100-200 m 100%, 200-400 m 100%, 400-700 m 18%, 700+ m 0%
    wrong pairing rows     : 0   identity switches: 0   duplicate frames: 0   objects: 1
    range error (range_m - true), median / 90th pct of |error|, frames:
         0-100 m:   -0.48 m /   0.51 m   (109)
       100-200 m:   -0.44 m /   0.47 m   (71)
       200-400 m:   -0.55 m /   0.62 m   (145)
       400-700 m:   -0.40 m /   0.59 m   (32)
```

Reading: each worker is reported from the radar's first confirmation (802 / 947 m) and continuously to the end; named `person` from 452 / 386 m; no wrong pairings, identity switches or duplicates; the range error (-0.4 / -1.2 m) is the unmeasured offset between the radar and the GNSS antenna.

Our own scoring on hindsight labels (not `evaluate.py`): workers at 0.30 or above from 783 / 926 m (near / far), named `person` from 452 / 385 m. Rows matching neither person are not scored there; section 4 covers them.

## 4. Switches: what works and what does not

| echo (ride) | class word by range | confidence |
|---|---|---|
| near worker | `object` 801-639 m, `object at switch` 637-454 m, `person` from 452 m | 0.20 -> 0.43 -> 0.84 -> 0.97 |
| far worker | `object` 945-559 m, `object at switch` 557-385 m, `person` from 384 m | 0.20 -> 0.44 -> 0.87 -> 0.97 |
| tripod | `object` 1166-100 m, `tripod` in its last 38 pictures | 0.40-0.60 until 230 m, then 0.94 |
| switch-2 echo | `object` 792-659 m, `object at switch` from 657 m until passed | 0.40-0.71; 101 s at 0.30 or above |
| switch-1 echo | `object at switch` 98 m until passed | 0.20 -> 0.40; 10 s at 0.30 or above |

Per track: at most 2 class changes, no step over 0.2 between pictures (largest +0.09 / -0.03). Outside (simulated radar): branch, box, lying bicycle, ladder, wheelchair and lying person on a turnout are `object at switch` at alarm level until named; none is called `switch`, none loses its alarm to a clear look. Wrong words that remain: box and bicycle end as `tripod`; a switch lever and a gate are `person`.

**Span start and end, against by-eye labels: 10 m is not reached.** On the yard turnout used for tuning, three of four ends are within 5 m and one is 21 m off (labels not blind). On the ride, whose four turnouts are under construction (rails laid in, not connected): one found to -5 / -15 m (start within 10 m from 143 m ahead), one to +20 / +5 m, two missed. Recording 54 (seen during tuning): -35 / 0 m. **The one fresh place, labelled before any detector output was seen (recording 48): the end where the tracks part is right (-8 m), the blade tips are not found: the span runs on 254 m.** What limits it: the segmenter's rail-track band fuses two tracks that run close, so "wide" goes on after the blade tips; blade tips are 1-3 px wide beyond 80 m; our labels are +-10 to 15 m from one labeller. False spans: 1 in 1.1 km (ride), 3 in 0.9 km (54), 0 on 0.8 km of plain and parallel track, 6 on a 2 km yard stretch (unlabelled).
**A rail-level cue finds the blade tips better (study, not in the delivered version).** Tracing the rails as thin lines in a bird's-eye strip of our track, a line that leaves one of our rails at 1 in 80 to 1 in 5 marks the tips. Blade tips within 10 m on 4 of 7 labelled switches: ride A +2 m, B +7 m, C 0 m (from 50-95 m ahead), and **the fresh place, recording 48: -5 m from 55 m ahead**; the yard turnout (-22 / -30 m) and recording 54 (-30 m) fail, partly because those external packages have no single line coordinate. False spans: 0 on plain and parallel track, but 7 on the 2 km crossing stretch. Band width and rail lines are right on different switches.
**Best combination found (study):** the blade tips from the ELBOW of a two-segment fit to the band's width per image row along the line (gravel removed by DINOv3), the other end from the sudden widening of the band (jump rule). On the tuning switches (4 on the ride, the yard turnout twice) 10 of 12 ends are within 10 m (tips within about 6 m on three ride switches). On the two validation switches it reaches 1 of 4 ends within 10 m (recording 48's tips +10 m), and it flags 3-4 false switches per km where a neighbouring track or a crossing widens the band. So switch ends are measured, not solved.

![f2](report_figs/fig2_switch_naming_v38e.png)
*Figure 2. Class word and confidence of each echo against range.*

## 5. How results were checked beyond `evaluate.py`

- **A 30-minute evaluation** per version: the ride against hindsight labels and 25 external packages. v38e against its predecessor: every range and external figure equal; no real thing is called `switch` any more; new: 38 alarm rows on the two switch echoes nearer than 28 m.
- **External data.** RailGoerl24 resampled to our lens, **simulated radar**: persons named from a median of 680 m (630 m with a competing echo); 8 of 9 objects alarmed, median 84 m; without radar, persons from 201 m.
- **One held-out read**, on the frozen predecessor v32b: four far persons at unseen places named from 603-682 m. The switch work has none.
- **Live run.** `results.csv` is a full `inject.py` run, all networks live: 2,529 rows, at most 5 per picture, 0 rejected; 778 of 778 pictures identical to the cached development run.
- **Dusk and fog copies** of the ride (predecessor): dusk clean, fog not.

**Not checked.** One ride, two workers: every ride number is in-sample. External objects: two places, one recording per kind. Simulated radar: no ghosts, no multipath. One fresh switch; no second labeller.

## 6. Where it breaks, and what next

- **Every echo alarms until passed**, also an empty switch's: the safe choice, and the costly one.
- **Fog (800 m visibility):** the switch-2 echo is named `person` in 125-140 pictures (predecessor).
- **Beyond about 450 m** one body cannot be assigned among echoes 50 m apart; the far worker is named at 385 m, **42 m later than our earlier submission**.
- **Mask-sensitive.** With the segmenter's resize done on the GPU (1.2 % of pixels differ) the two workers fuse into one piece at 300-230 m and the far worker loses `person` for 24 s.
- **Not real time:** 449 ms per picture (median, free T4) against 200 ms. Tested, not kept: two full-resolution crops (261 against 279 ms); half-size frame + native far window (118 ms, but 11 ids and a wrong `person`); whole-frame pass every second picture (427 / 164 ms, tripod named `person`). Camera-only detectors off: -80 ms, ride unchanged within 0.04; outside, things without radar are found far later.
- **Withdrawing a wrong `person`** (lever) after 5 s without a body also takes the word from a real lying person for 8 s: not used.

**Next:** rail-level cues for the blade tips (a rail mask, not a track-bed mask) and labels from a second person; a second camera witness for thin things, so that empty switch echoes can be released; real radar from other lines; a lighter segmenter.

## 7. Tools, models, data, AI assistants, and the record of `evaluate.py`

- **Models** (PyTorch, transformers, OpenCV; all pretrained, none fine-tuned): Mask2Former Swin-L with Mapillary Vistas weights (code MIT, data non-commercial); DINOv3 ViT-S/16 (Meta's DINOv3 licence, gated); dino.txt on DINOv2 ViT-L/14 (Apache-2.0).
- **Public data:** RailGoerl24 (external checks and the store).
- **AI assistant:** the work was done with an AI coding assistant, Claude, under the author's direction. It wrote the code, ran the experiments, made the hindsight and switch labels from frames, and wrote the audits and this draft. The author set goals and rules, chose between forms, and reviewed results.
- **`evaluate.py`** has never been read. It has been run three times: on an earlier final result (v11 / v13); on 12 Dec 2026, at the author's request, on a development candidate that was not submitted; and once on this submission for section 3. Nothing was tuned on any of its outputs.
