# How the submitted system (v16) combines its sources, in plain words

Written for a reader who knows basic statistics but not computer vision or radar. Every number below is in the
code: `solution/params.py`, `solution/confidence.py`, `solution/perception.py`, `solution/cue_llr.json`.

## The short version

Nothing is reported unless the **radar** has found it. The radar says *something is at 400 m*; the **camera** is
then asked *what does the picture show at the spot where a thing 400 m away would stand?* Each answer nudges one
running score up or down. The **map** can lower the score near a known bridge. The score is turned into a
probability, and that probability is the confidence in the output. A separate, much stricter path lets the camera
report a **person** the radar has not seen.

So it is not a vote between equal sensors: **radar decides that something exists and how far away it is; the camera
decides how sure we are and whether it is a person; the map only ever lowers the score.**

## Who does what

| Source | What it gives | How it is used |
|---|---|---|
| Radar | A distance (no direction, no picture) to things on our track, every 0.8 s, with a track id | Creates every object, gives its distance, adds a capped amount of evidence |
| Train position (INS) | Speed, tilt, an odometer | Turns radar distances into a fixed position along the line; corrects the picture for tilt |
| Camera + one neural network (Mask2Former) | A class for every pixel: rail track, person, car, vegetation, sky… | Gives the camera evidence (below). There is **no separate object classifier**: "person" comes from the same pixel labels |
| OpenStreetMap | Positions of 3 mapped bridges | Lowers the score of a radar object close to one |
| Radar strength (RCS) | How strongly the object reflects | **Not used** |

## What happens every frame

1. **Radar objects.** A radar track becomes an *object* after 3 reports that agree on a still position. Its distance
   now = its fixed position minus how far the train has driven since.
2. **Where to look in the picture.** On flat ground, distance maps to a picture row (further away = higher up). So
   for each object we know which row its feet should be on, and roughly how tall a 1.7 m person would be there.
3. **Match picture blobs to objects.** Touching pixels with the same non-background label form a *blob*. Each object
   is paired with at most one blob, choosing the pairing with the smallest total mismatch (is the blob's bottom on
   the expected row, is its height plausible). A blob can serve only one object.
4. **Read the camera's answer for this object** (one row of a lookup table):
   - what is there: nothing / a person blob / another-thing blob;
   - how much of the rail band directly behind it is hidden (low / mid / high / not measurable);
   - whether the rails look unusually wide there (a sign of a switch).
   The table is chosen by how many pixels tall a person would be at that distance, because far-away things are
   harder to see. If something nearer blocks the view of that spot, the camera gives **no** evidence (not "clear").
5. **Update the score** (next section), apply the map, apply the minimum, decide the class.
6. **Write the row** if the score is high enough.

## The score

The score is kept in *log-odds*, the scale logistic regression uses (0 = 50 %, −2 ≈ 12 %, +2 ≈ 88 %), so evidence
from different sources can simply be added.

    score = start + radar evidence + camera evidence (− map penalty)
    confidence = 1 / (1 + e^(−score))

- **Start:** −2 (12 %).
- **Radar evidence:** +0.35 at confirmation and +0.35 for each further agreeing report, at most +1 (reached after 3 reports). While the radar stops measuring
  the object, −0.01 per second. **Radar alone therefore reaches at most −2 + 1 = −1, i.e. 27 %**, which is below the
  alarm level on purpose: radar cannot tell a person from a railway switch.
- **Camera evidence:** each frame, the table cell from step 4 gives a number: log P(this observation | object there)
  / P(this observation | clear track), positive if it looks like an object, negative if it looks like clear track.
  It is multiplied by 0.15 (consecutive frames are not independent) and capped at ±2 per frame. The running sum is
  multiplied by 0.97 before each new frame is added, so old frames fade (a memory of about 33 frames, 6.6 s), and is
  kept between −4 and +5.
- **Map penalty:** if the object is within max(8 m, 3 % of its distance) of a mapped bridge, −1.

Then three rules:

1. **Minimum:** a confirmed radar object never goes below 16 %, also for up to 60 s after the radar loses it. The
   camera can make it a low-confidence report, but cannot make it disappear. (Not at a mapped structure; candidate
   v18 changes this, PR #106.)
2. **Reported** if confidence ≥ 15 %. **Alarm** means confidence ≥ 30 %.
3. **Class:** `person` if confidence ≥ 30 % **and** a separate person score is above 2; otherwise `obstacle`. The
   person score adds +1 for each frame the matched blob is labelled person, −1 for another-thing blob, 0 for
   nothing, fades by 0.97 per frame, and only counts once a person would be at least 14 pixels tall there.

**Example.** A radar object with full radar evidence and no camera evidence: −2 + 1 = −1 → 27 % (reported, no
alarm). If the camera adds +2 over a few frames: −2 + 1 + 2 = +1 → 73 % (alarm). If the camera keeps seeing clear
track (−3): −4 → 2 %, but the minimum keeps it at 16 %.

## The camera-only path (no radar track)

Separate and strict. A blob labelled person, at least 20 pixels tall, within 1.5 m of the track, with its feet
visible, and not explained by any radar object, must be seen in 10 of the last 12 frames (about 2.4 s). Then it is
reported as `person` with a fixed confidence of 0.6 and a distance read from its foot row (less accurate than radar
beyond about 150 m).

## What is not combined today (known gaps, each has a GitHub issue)

- Radar reflection strength is ignored ("big objects first" was never built).
- Only one camera network; no second detector (the comparison of 11 candidates passed none, see #88, #121).
- The map only lowers scores; it never adds evidence, and it knows bridges only, not switches or signals.
- The camera's own distance estimate is used only on the camera-only path, never to correct a radar distance.
- There is no camera-health signal: a blind camera looks like an empty track (#166).

Where each number comes from, and whether it was tuned on the ride: `eval/out/magic_numbers.md`.
