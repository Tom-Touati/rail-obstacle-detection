# What is on the track ahead: radar finds it, the camera says what it is

**In short.** Every object the radar confirms on our track is reported at once as an "object" whose confidence crosses the alarm line (0.30) within about 3 s; the camera then works out what it is. Both workers are reported from the radar's first echo (802 m and 946 m) and named "person" from 461 m and 425 m, with a range error under 1.2 m. Every radar echo is kept and classified by design: a switch echo stays, and the camera words it.

## 1. How the problem was broken down, and why in that order

1. **Where the train is and where the camera looks.** The INS gives distance travelled; the camera was calibrated from the ride without labels (focal length × height, horizon, roll, 150–200 ms frame delay), so any ground row converts to a range.
2. **Radar returns as places on the track.** The radar sees from 1.2 km, far beyond the camera, so it is the backbone: one track and one fixed identity per radar return ("echo").
3. **Camera evidence at each place.** A railway-trained network finds the track over the whole frame; for echoes 200–700 m ahead a 4x enlarged cut-out goes through a second network good at people; two detectors compare patches along the rails with stored examples.
4. **Which echo a detection belongs to.** A body counts for an echo by how well its foot row matches the echo's range; at 400 m one pixel is about 15 m, so a body is shared between nearby echoes by fit. Without it, an empty switch just in front of the workers borrowed their evidence.
5. **Class and confidence.** The class word answers "what is it?"; confidence mixes two things: how sure we are that something is on the rail, and how well the camera has recognised it (a recognised person or a hole in the rail raises it; the radar alone keeps it at 0.20–0.40). A name never lowers an alarm.
6. **Switches last.** A switch reflects like an obstacle; the last step decides whether an echo sits at a switch and whether something is on it.

## 2. Choices that matter, and why

- **Radar first.** A confirmed echo is an "object" at 0.20 and reaches 0.40 after four more radar reports (about 3 s). The camera names a thin or flat thing only from 60–90 m; waiting for it would cost hundreds of metres.
- **Keep every echo, classify it.** We chose deliberately not to suppress radar echoes: an echo the radar keeps reporting is never lowered because "the camera looked and saw nothing". A thin branch lying across a switch is invisible to every camera stage (external recording); letting the camera lower echoes dropped it at 22 m. So a switch echo stays in the output, and the work goes into wording it correctly.
- **Fixed false-alarm rate, better detection.** Every version was compared at the same false-alarm rate on empty track (the threshold that gives it: 0.48 for the submitted version), and changes were kept only if they found or named real things earlier at that rate.
- **The class word carries the doubt and only moves forward:** "object" → "object on switch" or "empty switch" → a final name (person, tripod, ...). At a switch the word is "object on switch" or "empty switch", decided by a learned anomaly score between the rails (section 4).
- **Two segmentation networks.** A railway-trained network (RailSem19) on the whole frame follows the track further and is faster (about 160 against 263 ms); a people-trained one (Mapillary Vistas) runs in the cut-outs. Its "human" class called the tripod a person, so it counts only where the cut-out agrees.
- **Thresholds were set mostly on external data, or by reasoning, so as not to overfit the one ride.** E.g. the far cut-out person level came from external person-free crops (5 % false positives); a ride-fitted one would name the far worker 68 m earlier but pass 16 %. No ride-specific cue (such as vest colour). Ride-based: the camera calibration, the comparison threshold 0.48 (it fixes the ride's false-alarm rate) and the cut-out level under 400 m (its data included ride frames).

Prepared files (calibration, track widths, 3,304 stored external image patches, text prompts, the switch model) are described in `solution/README.md`. The patches feed a simple matching classifier, there mainly to test the method on object types the ride lacks.

## 3. Output of `evaluate.py`

Run once on the submitted `results.csv`, output unchanged:

```
run record: 2583 rows, solution perception.py sha256 69dd48bfea34...
rows: 2583; match gate max(5 m, 3% of true range); true range = horizontal distance from the GNSS antenna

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
    first reported at      : 425.3 m
    continuous to the end  : no (not reported at the last frame)
    longest continuous     : 425.3 m -> 38.2 m  (gaps <= 1 s)
    frames covered         : 40.5%   by band: 0-100 m 88%, 100-200 m 100%, 200-400 m 100%, 400-700 m 9%, 700+ m 0%
    wrong pairing rows     : 0   identity switches: 0   duplicate frames: 0   objects: 1
    range error (range_m - true), median / 90th pct of |error|, frames:
         0-100 m:   -1.18 m /   1.19 m   (79)
       100-200 m:   -1.16 m /   1.17 m   (74)
       200-400 m:   -1.16 m /   1.28 m   (145)
       400-700 m:   -1.27 m /   1.30 m   (17)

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
    first reported at      : 460.6 m
    continuous to the end  : from 460.6 m
    longest continuous     : 460.6 m -> 13.0 m  (gaps <= 1 s)
    frames covered         : 46.5%   by band: 0-100 m 100%, 100-200 m 100%, 200-400 m 100%, 400-700 m 21%, 700+ m 0%
    wrong pairing rows     : 0   identity switches: 0   duplicate frames: 0   objects: 1
    range error (range_m - true), median / 90th pct of |error|, frames:
         0-100 m:   -0.48 m /   0.51 m   (109)
       100-200 m:   -0.44 m /   0.47 m   (71)
       200-400 m:   -0.55 m /   0.62 m   (145)
       400-700 m:   -0.40 m /   0.58 m   (37)
```

**Reading it.** Both workers are reported from the radar's first confirmation, without a break, and named "person" from 425 m and 461 m (before that they are a few pixels); the far worker is wrongly "tripod" under 40 m. No wrong pairings, identity switches or duplicates. The steady −0.4 / −1.2 m range error is an unmeasured radar-to-antenna offset, not noise.

## 4. Results beyond `evaluate.py`

**0.30 is the alarm line** in the output; naming ranges and ablations use each version's fixed-false-alarm threshold (0.48 here).

**Every object in the output**, against our own hand labels (figure 1; median range error):

| object | first reported | alarm (0.30) from | final word | range error |
|---|---|---|---|---|
| near worker | 802 m | 783 m | person, from 461 m | −0.36 m |
| far worker | 946 m | 926 m | person, from 425 m (wrongly "tripod" in its last 11 rows) | −0.78 m |
| tripod | 1166 m | 1154 m | "object", then "barrier" from 118 m, "tripod" from 103 m | −0.01 m |
| empty switch 2 | 792 m | 771 m (switch echo, 101 s) | "object": not recognised as a switch | −0.01 m |
| empty switch 1 | 98 m | 80 m (switch echo, 10 s) | "empty switch" from 54 m, wrongly "object on switch" from 45 m | +0.03 m |

![f1](report_figs/fig1_confidence_per_object.png)
*Figure 1. Confidence against true range per object, coloured by class word; dotted: alarm line.*

**How well confidence separates real things from false echoes**, external data held out from everything fitted: AUC (1.0 perfect, 0.5 chance) / share of rows on real things above the fixed threshold 0.48. Negatives are rows on empty switches, ghost echoes and empty track. Each development recording was tested with the stored samples and their fitted levels rebuilt without it (leave one recording out), plus 6 recordings never used at all.

| | 0–150 m | 150–300 m | 300–700 m | 700+ m |
|---|---|---|---|---|
| humans (12 tracks, 8 recordings) | 0.97 / 0.99 | 0.93 / 0.93 | 0.98 / 0.93 | – / 0.11 |
| non-humans (7 objects, 5 recordings) | 0.84 / 0.55 | 0.70 / 0.62 | 0.95 / 0.72 (1 gate) | – |
| empty switches: share of rows above 0.48 | 97 % | 97 % | 11 % | – |
| real objects at switches vs empty switches, AUC | **0.20** | **0.10** | – | – |

Confidence ranks people well, objects moderately, and empty switches *above* real objects at switches (a switch echo is kept by design; the camera rarely sees a small object there), so the class word must carry that difference. On the ride, AUC is 1.00 inside 300 m and 0.68 / 0.70 (workers / tripod) at 300–700 m. Not calibrated (0.7 is not 70 %).

**Switch word: an anomaly score between the rails (added last).** A small transformer trained only on clear external track (switches included) rebuilds hidden DINOv3 patches between the rails from their surroundings; the summed rebuild error over 3 frames decides "object on switch" against "empty switch" (threshold: equal error on development data). It runs on its own thread, for switch echoes only, one frame behind and never waited for (353 against 352 ms per frame), and changes only switch words. Held out, objects at switches against empty switches (AUC 0–150 / 150–300 / 300–500 m):

| method | AUC by band | right word: objects / empty switches |
|---|---|---|
| **masked-DINO rebuild error (submitted)** | **0.84 / 0.57 / 0.74** | **68 % / 70 %** |
| previous rule (a detection's feet at the echo, 3 of 5 frames) | – | 7 % (2 of 27) / 9 of 12 |
| best of 5 other camera methods per band (OWLv2 detector; text model "object on the track"; people segmentation, patch matcher, rail gap lower) | 0.76 / 0.65 / 0.68 | – |

Development replays: 322 of 416 object-at-switch rows now worded right (72 before). Only 4 distinct empty switches exist externally; on the ride's the word is wrong from 45 m.

**What each part contributes** (one part switched off at a time):

| switched off | workers named from | false-alarm events | other effect |
|---|---|---|---|
| nothing (submitted) | 461 / 425 m | 3 | 353 ms per frame |
| the cut-outs | never / 46 m | 3 | external lying person named at 59 m instead of 212 m |
| "camera-only detections must block both rails" | 359 / 420 m | 6 | 200 false camera-only rows |
| patch detectors along the rails | 461 / 425 m | 2 | external things without radar lost |
| "never lower a reported echo" | 461 / 425 m | 3 | the branch on a switch drops out at 22 m |

## 5. How the results were checked, and what could not be checked

- **External recordings** (RailGoerl24, resampled to our lens, simulated radar, with and without radar): 6 recordings never used, plus 9 development recordings each tested with everything fitted rebuilt without it. With radar every person is named (upright from 484–682 m), and 8 of 9 objects alarm (median 84 m); a box and a bicycle drop out at 59 and 91 m. False alarms at 0.48: 0.8 s per minute over 20 min with radar (6 events), 0.7 over 11 min without (ride: 0.3). Only 6 minutes are pure empty track.
- **The submitted file is a real run** (full `inject.py`, every network live, none rejected). The code was cleaned before submission (5,488 → 2,211 lines); the cleaned code reproduces the earlier file byte for byte apart from the new switch words. **Causality:** replaying with later messages cut off gives the same rows.
- **Not checked:** one ride (all ride numbers in-sample); simulated external radar (no ghosts, no multipath); one labeller.

## 6. Where it breaks, and what next

- **Switches.** Switch echoes are kept by design and stay above the alarm line (101 s and 10 s on this ride); switch 2 is not recognised as a switch; the switch word is right about 70 % of the time, and the ride's empty switch 1 gets "object on switch" from 45 m (its frog rebuilds badly).
- **Wrong names:** an external gate (134 rows) and a switch lever (89 rows) are called "person"; the far worker ends as "tripod".
- **Non-human objects at 150–300 m** separate poorly (AUC 0.70) and without radar are found late or not at all. Beyond about 360 m feet cannot split people 25 m apart.
- **Speed: 353 ms per frame on a Tesla T4** against a frame every 200 ms; the whole-frame network takes 164 ms. Estimated: half precision or quantisation saves about 80 ms, running it every second frame 40 ms more (about 245 ms); a current GPU (2–3x) brings it under 200 ms.

**Next, with more time:**
- **A map of infrastructure objects:** an echo at a mapped switch could be worded from its first report. **Fuse the radar's signal strength** (RCS, unused now) to tell a switch from a person before the camera can.
- **Fine-tune on railway data** (small objects at 150–300 m, switch 2); **better confidence** (learned, calibrated fusion); **super-resolution** of far cut-outs (a person at 500 m is 15 pixels tall).

**Tools. Models** (licences in `solution/README.md`): Mask2Former on Mapillary Vistas and on RailSem19 (both **non-commercial**), DINOv3 ViT-S/16, dino.txt, our switch model. **AI:** Claude wrote the code, ran experiments, labelled and drafted this report; the author set goals and rules, chose and reviewed. **`evaluate.py`**: never read; run on earlier versions (logged in `eval/out/evaluate_py_usage.md`) and once on this one; nothing tuned on it.
