# What is on the track ahead: radar finds it, the camera says what it is

**In short.** Every object the radar confirms on our track is reported at once as an "object" whose confidence crosses the alarm line (0.30) within about 3 s; the camera then works out what it is. Both workers are reported from the radar's first echo (802 m and 946 m) and named "person" from 461 m and 425 m, with a steady range error of −0.4 m (near) and −1.2 m (far).

## 1. How the problem was broken down, and why in that order

1. **Where the train is and where the camera looks.** The INS gives distance travelled. The camera was calibrated from the ride without labels: ground points tracked between frames against the INS distance give focal length × height = 10,572 px·m (±1.5 %); the rail spacing gives the height (2.27 m), so the focal length is 4,655 px, 9 % above nominal; the rails' vanishing point gives horizon and roll (1.0°); frames match the INS 150–200 ms before their time stamp. A ground point at image row v is at range 10,572 / (v − horizon row); at 400 m one pixel is about 15 m.
2. **Radar returns as places on the track.** The radar sees from 1.2 km, far beyond the camera, so it is the backbone: one track and one fixed identity per radar return ("echo").
3. **Camera evidence at each place.** A railway-trained network finds the track over the whole frame; for echoes 200–700 m ahead a 4x enlarged cut-out goes through a second network good at people; two detectors compare patches along the rails with stored examples.
4. **Which echo a detection belongs to.** A body counts for an echo by how well its foot row matches the echo's range; far away a body is shared between nearby echoes by fit. Without it, an empty switch just in front of the workers borrowed their evidence.
5. **Class and confidence.** The class word answers "what is it?"; confidence mixes two things: how sure we are that something is on the rail, and how well the camera has recognised it (a recognised person or a gap the object cuts in the detected rails raises it; the radar alone keeps it at 0.20–0.40). A name never lowers an alarm.
6. **Switches last.** A switch reflects like an obstacle; the last step decides whether an echo sits at a switch and whether something is on it.

## 2. Choices that matter, and why

- **Radar first.** A confirmed echo is an "object" at 0.20, 0.40 after four more reports (about 3 s); the camera names a thin or flat thing only from 60–90 m.
- **Keep every echo, classify it.** An echo the radar keeps reporting is never lowered because "the camera saw nothing": a thin branch lying across a switch is invisible to every camera stage (in a public railway video, RailGoerl24); letting the camera lower echoes dropped it at 22 m. So a switch echo stays, and the work goes into wording it.
- **Fixed false-alarm rate.** Versions were compared at the threshold that gives 0.3 s of alarm per minute on the ride's empty track (0.48 for the submitted version); a change was kept only if it found or named real things earlier at that rate.
- **The class word carries the doubt and only moves forward:** "object" → "object on switch" or "empty switch" → a final name (person, tripod, ...). At a switch the word is "object on switch" or "empty switch", decided by a learned anomaly score between the rails (section 4).
- **Two segmentation networks.** A network trained on railway scenes (RailSem19) on the whole frame follows the track further and is faster (about 160 against 263 ms); one trained on street scenes (Mapillary Vistas), good at people, runs in the cut-outs. Its "human" class called the tripod a person, so it counts only where the cut-out agrees.
- **Thresholds were set mostly on external data, or by reasoning, so as not to overfit the one ride.** E.g. the far cut-out person level lets 5 % of external person-free crops through; a level fitted on the ride named the far worker earlier but let 16 % through. No ride-specific cue (such as vest colour). Set on the ride: the calibration and track widths (without labels), the threshold 0.48, and the cut-out level under 400 m.

Prepared files (calibration, track widths, 3,304 stored external image patches, text prompts, the switch model) are described in `solution/README.md`. The patches feed a nearest-example classifier for object types the ride lacks.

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

**Reading it.** Both workers are reported from the radar's first report (so 700+ m coverage is partial), without a break, and named "person" from 425 m and 461 m (under 17 px tall before that); the far worker is wrongly "tripod" under 40 m. No wrong pairings, identity switches or duplicates. The range error is a steady bias, not noise (spread under 0.2 m). A radar-to-antenna offset would be equal for both workers, so it explains at most −0.4 m; the far worker's extra 0.8 m is unexplained.

## 4. Results beyond `evaluate.py`

**Two levels:** 0.30 is the alarm line in the output; 0.48 (the fixed false-alarm level, section 2) is used to compare versions.

**Every object above the alarm line**, against our own hand labels (figure 1; median range error). Switches 1 and 2 are two empty switches on the ride:

| object | first reported | alarm (0.30) from | final word | range error |
|---|---|---|---|---|
| near worker | 802 m | 783 m | person, from 461 m | −0.36 m |
| far worker | 946 m | 926 m | person, from 425 m (wrongly "tripod" in its last 11 rows) | −0.78 m |
| tripod | 1166 m | 1154 m | "object", then "barrier" from 118 m, "tripod" from 103 m | −0.01 m |
| empty switch 2 | 792 m | 771 m (switch echo, 101 s) | "object": not recognised as a switch | −0.01 m |
| empty switch 1 | 98 m | 80 m (switch echo, 10 s) | "empty switch" from 54 m, wrongly "object on switch" from 45 m | +0.03 m |
| camera-only, nothing there | 59 m | 59 m (1.2 s) | "object" | – |

![f1](report_figs/fig1_confidence_per_object.png)
*Figure 1. Confidence against true range per object, coloured by class word; dotted: alarm line.*

**How well confidence separates real things from false echoes** on external recordings: AUC (1.0 perfect, 0.5 chance) / share of rows on real things above 0.48. Negatives: rows on empty switches, ghost echoes (a simulated second echo 50 m in front) and empty track. 6 recordings fed no prepared file; each of the other 9 was scored with the stored image patches rebuilt without it. The design was shaped while watching all of them.

| | 0–150 m | 150–300 m | 300–700 m | 700+ m |
|---|---|---|---|---|
| humans (12 tracks, 7 recordings) | 0.97 / 0.99 | 0.93 / 0.93 | 0.98 / 0.93 | – / 0.11 |
| non-humans (7 objects, 5 recordings) | 0.84 / 0.55 | 0.70 / 0.62 | 0.95 / 0.72 (one object, a gate) | – |
| empty switches: share of rows above 0.48 | 97 % | 97 % | 11 % | – |

Confidence ranks people well, objects moderately, and empty switches *above* real objects at switches (AUC 0.20 / 0.10); the switch word separates them (below). On the ride, AUC is 1.00 inside 300 m and 0.68 / 0.70 (workers / tripod) at 300–700 m. Not calibrated (0.7 is not 70 %).

**Switch word: an anomaly score between the rails (added last).** A small transformer trained only on clear external track (switches included) rebuilds hidden DINOv3 patches between the rails from their surroundings; the summed rebuild error over 3 frames decides "object on switch" against "empty switch" (threshold: equal error on development data). It runs on its own thread, for switch echoes only, one frame behind and never waited for (+1 ms per frame), and changes only switch words. Objects at switches against empty switches, each recording scored by a model trained without it (the method was chosen on the same samples; AUC 0–150 / 150–300 / 300–500 m):

| method | AUC by band | right word: objects / empty switches |
|---|---|---|
| **rebuild error between the rails (submitted)** | **0.84 / 0.57 / 0.74** | **68 % / 70 %** |
| previous rule (a detection's feet at the echo, 3 of 5 frames) | – | 2 of 27 / – (new score: 20 of 27) |
| best of 5 other camera methods per band (OWLv2 detector; text–image model; people segmentation, stored-patch matcher, rail gap lower) | 0.76 / 0.65 / 0.68 | – |

Full replays of the external recordings: objects at switches worded right in 322 of 416 rows (72 before), empty switches 7 of 12 (9 before). Only 4 empty switches exist externally.

**What each part contributes** (one part switched off at a time):

| switched off | workers named from | false-alarm events | other effect |
|---|---|---|---|
| nothing (submitted) | 461 / 425 m | 3 (2 switch echoes, 1 camera-only) | 353 ms per frame |
| the cut-outs | never / 46 m | 3 | external lying person named at 59 m instead of 212 m |
| "a camera-only detection must cut both rails" | 359 / 420 m | 6 | camera-only rows 54 → 200 |
| patch detectors along the rails | 461 / 425 m | 2 | external things without radar lost |
| "never lower a reported echo" | 461 / 425 m | 3 | the branch on a switch drops out at 22 m |

## 5. How the results were checked, and what could not be checked

- **External recordings** (resampled to our lens, simulated radar, with and without radar; the same 6 + 9 recordings as in section 4). With radar every person is named (upright from 484–682 m), and 6 of 7 objects pass 0.48 (median 109 m; not the branch on a switch); a box and a bicycle drop out at 59 and 91 m. False alarms at 0.48: 0.8 s per minute over 20 min with radar (6 events), 0.7 over 11 min without (ride: 0.3). Only 6 minutes are pure empty track.
- **The submitted file is a real run** (full `inject.py`, every network live, none rejected). The cleaned code reproduces the earlier output exactly, apart from the new switch words. **Causality:** replaying with later messages cut off gives the same rows (4 cut points, 5,240 rows, 0 differences, on the submitted code).
- **Not checked:** one ride (all ride numbers in-sample); simulated external radar; one labeller.

## 6. Where it breaks, and what next

- **Switches.** Switch echoes stay above the alarm line (101 s and 10 s here); switch 2 is not recognised as a switch; the switch word is right about 70 % of the time and wrong on the ride's switch 1.
- **Wrong names:** an external gate and a switch lever are called "person"; the far worker ends as "tripod". **Non-human objects at 150–300 m** separate poorly (AUC 0.70) and without radar are found late. Beyond about 360 m feet cannot split people 25 m apart.
- **Speed: 353 ms per frame on a Tesla T4** against a frame every 200 ms; the whole-frame network takes 164 ms. Estimated (not measured): an optimised runtime (TensorRT, int8) saves about 80 ms and running the whole-frame network every second frame 40 ms more (about 235 ms); a current GPU (2–3x) brings it under 200 ms.

**Next, with more time:** a **map of infrastructure objects**, so an echo at a mapped switch is worded from its first report; **fuse the radar's signal strength** (RCS, unused now) to tell a switch from a person early; **fine-tune on railway data** (small objects at 150–300 m, switch 2); **learned, calibrated confidence**; **super-resolution** of far cut-outs (a person at 500 m is 15 pixels tall).

**Tools:** Mask2Former on Mapillary Vistas and RailSem19 (both **non-commercial**), DINOv3 ViT-S/16 and its text model, the switch model above. **AI:** Claude wrote the code, ran experiments, made the labels and drafted the report under the author's direction. **`evaluate.py`**: never read; run once on this file (earlier runs logged); nothing tuned on it.
