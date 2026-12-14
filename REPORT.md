# What is on the track ahead: radar finds it, the camera says what it is

**In short.** Every object the radar confirms on our track is reported at once as an "object" whose confidence crosses the alarm line (0.30) within about 3 s; the camera then works out what it is. Both workers are reported from the radar's first echo (802 m and 946 m) and named "person" from 461 m and 425 m, with a range error under 1.2 m. The cost: empty switches also reflect, and we never silence what the radar still sees, so they alarm until passed.

## 1. How the problem was broken down, and why in that order

1. **Where the train is and where the camera looks.** The INS gives the distance travelled; the camera was calibrated from the ride itself without labels (focal length times height, horizon, roll, a 150–200 ms frame delay), so any ground row converts to a range.
2. **Radar returns as places on the track.** The radar sees from 1.2 km, far beyond where the camera can name anything, so it is the backbone: one track per radar return ("echo"), one row per track, an identity that never changes.
3. **Camera evidence at each place.** A network trained on railway scenes finds the track over the whole frame. For echoes 200–700 m ahead, a 4x enlarged cut-out around the radar range goes through a second network that is good at people. Two further detectors compare image patches along the rails with stored examples of rail and of obstacles.
4. **Which echo a detection belongs to.** A body counts for an echo according to how well its foot row matches the echo's range: within metres near the train, but at 400 m one pixel is about 15 m, so a body is split between nearby echoes by how well it fits each. Without this, an empty switch 50–75 m in front of the workers borrowed their evidence (confidence 0.71 in an earlier version; now 0.40–0.56).
5. **Class and confidence, kept apart.** Confidence answers "is something on the rail here?", the class word "what is it?". A name never lowers an alarm.
6. **Switches last.** A switch reflects like an obstacle, so the last step decides whether an echo sits at a switch, and words it accordingly.

## 2. Choices that matter, and why

- **Radar first.** A confirmed echo is an "object" at 0.20 and reaches 0.40 after four more radar reports (about 3 s). The camera names a thin or flat thing only from 60–90 m; waiting for it would cost hundreds of metres.
- **Safety over a clean picture.** An echo the radar keeps reporting is never lowered because "the camera looked and saw nothing". A thin branch lying across a switch is invisible to every camera stage (external recording); allowing the camera to lower echoes dropped it at 22 m. The price: empty switches alarm until passed.
- **The class word carries the doubt and only moves forward:** "object" → "object on switch" or "empty switch" → a final name (person, tripod, ...). At a switch, an echo is "object on switch" when a confident camera detection has its feet at the echo, and "empty switch" otherwise.
- **Two segmentation networks.** A network trained on railway scenes (RailSem19) runs on the whole frame: it follows the track much further and is faster (about 160 ms against 263 ms). A people-trained network (Mapillary Vistas) runs only in the cut-outs. The railway network's own "human" class called the tripod a person, so it counts only where the cut-out confirms a person.
- **Measuring track width correctly.** Far away the track is only 15–20 pixels wide, 10 of them blurred edge. Not removing that edge made distant plain track look as wide as a switch, and 1,165 rows on the workers and the tripod were wrongly worded as "at a switch".
- **Thresholds come from outside the ride or from reasoning.** The cut-out person level beyond 400 m was set on external person-free crops (5 % false positives); a ride-fitted level would have named the far worker 68 m earlier but passed 16 % of person-free crops. The foot tolerance comes from a 2-pixel foot error. No ride-specific cue (such as vest colour) is used. One exception: the cut-out level nearer than 400 m was set on data that included ride frames.

Prepared files (calibration, track widths, 3,304 stored image patches from external recordings, text prompts): sources in `solution/README.md`.

## 3. Output of `evaluate.py`

Run once on the submitted `results.csv`, output unchanged:

```
run record: 2583 rows, solution perception.py sha256 3141bfd1138d...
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

**Reading it.** Both workers are reported from the radar's first confirmation (947 m and 802 m) and without a break to the end; coverage beyond 700 m is limited only by when the radar first confirms them. They are named "person" from 425 m and 461 m: earlier than this the camera sees them as a few pixels, which is the main trade-off of naming only what the camera can support. The far worker's "person" stops in its last rows (under 40 m), where it is wrongly called "tripod". There are no wrong pairings, identity switches or duplicates. The range error is a steady −0.4 m and −1.2 m at every distance: an offset between the radar and the GNSS antenna that we could not measure, not noise.

## 4. Results beyond `evaluate.py`

Two thresholds appear below. **0.30 is the alarm line** in the output. To compare versions fairly, naming ranges and the ablations use the threshold at which each version produces the same amount of false alarm on empty track (0.48 for the submitted version).

**Every object in the output**, against our own hand labels (figure 1; median range error):

| object | first reported | alarm (0.30) from | final word | range error |
|---|---|---|---|---|
| near worker | 802 m | 783 m | person, from 461 m | −0.36 m |
| far worker | 946 m | 926 m | person, from 425 m (wrongly "tripod" in its last 11 rows) | −0.78 m |
| tripod | 1166 m | 1154 m | "object", then "barrier" from 118 m, "tripod" from 103 m | −0.01 m |
| empty switch 2 | 792 m | 771 m (false, 101 s) | "object": not recognised as a switch | −0.01 m |
| empty switch 1 | 98 m | 80 m (false, 10 s) | "empty switch" from 54 m | +0.03 m |

![f1](report_figs/fig1_confidence_per_object.png)
*Figure 1. Confidence against true range for every object in the output, coloured by class word. The dotted line is the alarm line.*

**How well confidence separates real things from false echoes** (area under the ROC curve: 1.0 perfect, 0.5 chance; previous version in brackets). Confidence ranks well but is not calibrated: 0.7 does not mean 70 %.

| | person | tripod / obstacle | small objects | lying person |
|---|---|---|---|---|
| ride, 300–700 m | 0.68 (0.59) | 0.70 (0.23) | – | – |
| external, all ranges | 0.93 (0.94) | 0.80 (0.81) | 0.70 (0.72) | 0.91 (0.90) |
| external, 150–300 m | 0.99 (0.94) | 0.97 (0.99) | **0.23** (0.11): below chance | 0.78 (0.78) |

**What each part contributes** (one part switched off at a time):

| switched off | workers named from | false-alarm events | other effect |
|---|---|---|---|
| nothing (submitted) | 461 / 425 m | 3 | 363 ms per frame |
| the cut-outs | never / 46 m | 3 | external lying person named at 59 m instead of 212 m |
| "camera-only detections must block both rails" | 359 / 420 m | 6 | 200 false camera-only rows |
| track-edge correction | 461 / 425 m | 3 | 1,165 false "at a switch" words |
| splitting bodies by foot fit | 461 / 427 m | 3 | needs a higher threshold for the same false alarms (0.59) |
| patch detectors along the rails | 461 / 425 m | 2 | external things without radar lost |
| "never lower a reported echo" | 461 / 425 m | 3 | the branch on a switch drops out at 22 m |
| people network on the whole frame too (previous version) | 452 / 385 m | 2 | 104 ms slower per frame; tripod held from 250 m, not 331 m |

## 5. How the results were checked, and what could not be checked

- **External recordings.** 25 test packages built from a public railway dataset (RailGoerl24), resampled to our lens, with people, boxes, bicycles, a ladder, a wheelchair, a branch and lying people on the track, and simulated radar. With radar, all persons are named (median 680 m) and 8 of 9 objects alarm (median 84 m), but a box and an upright bicycle drop out at 59 m and 91 m. False alarms: 0.6 s per minute. **These recordings are not fully held out:** the stored image patches came from them, and two of them set the naming levels.
- **The submitted file is a real run:** one full `inject.py` run with every network live, 2,583 rows, none rejected, identical row for row to the development run.
- **Causality.** Replaying the ride with later messages cut off gives the same rows.
- **Not checked.** One ride, two workers: every ride number is in-sample. External radar is simulated (no ghosts, no multipath). One labeller; external objects from two places.

## 6. Where it breaks, and what next

- **Empty switches alarm until passed** (101 s and 10 s on this ride), and switch 2 is not recognised as a switch.
- **Real objects at switches are first called "empty switch"** in external recordings (a branch, a box, two bicycles, a wheelchair, a ladder): no camera stage sees them beyond 100–200 m. Their alarm is kept; the word is wrong.
- **Wrong names:** an external gate is called "person" (134 rows at alarm level) and so is a switch lever (89 rows); the far worker ends as "tripod".
- **Small objects at 150–300 m** score below empty switches (AUC 0.23); without radar they are found late or not at all; beyond about 360 m two people 25 m apart cannot be told apart by their feet.
- **Speed: 360 ms per frame on a Tesla T4**, against a frame every 200 ms, and it needs a GPU. The whole-frame network takes about 164 ms of it. Estimates, not measured: half precision or quantisation (TensorRT) on that network saves about 80 ms, and running it on every second frame (keeping the cut-outs every frame) about 40 ms more, giving roughly 245 ms on a T4. A current GPU, two to three times faster than a T4, brings that under 200 ms.

**Next, with more time:**
- **Fine-tune on railway training data** (public datasets, other lines): a small-object detector for 150–300 m, where confidence is now below chance, and a rail-level switch detector so that switch 2 is recognised.
- **Better confidence estimation:** learn how radar and camera evidence combine, and calibrate it so that 0.7 means 70 %.
- **Super-resolution on far cut-outs:** at 500 m a person is about 15 pixels tall; recovering detail there would move naming earlier and separate nearby echoes.

## 7. Tools, models, data, AI assistance, and the record of `evaluate.py`

- **Models and data**, all pretrained, none fine-tuned by us: Mask2Former Swin-L on Mapillary Vistas (cut-outs) and a community Mask2Former fine-tune on RailSem19 (whole frame; no licence on its card), both datasets **non-commercial only**; DINOv3 ViT-S/16 (Meta's licence, gated); dino.txt on DINOv2. RailGoerl24 for external checks and stored patches.
- **AI assistance.** An AI coding assistant (Claude) wrote the code, ran the experiments, made the hand labels and drafted this report under the author's direction; the author set goals and rules, chose between options and reviewed results.
- **`evaluate.py`** was never read; it was run on an earlier submission, one unsubmitted version (at the author's request), the previously committed version, and once on this one. Nothing was tuned on it.
