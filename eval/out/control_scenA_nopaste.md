# Paste-free control for scenario A (audit AS1)

Package runs/control_scenA: scenario A's frames.csv, ins.csv, radar.json (with its synthetic radar tracks) and labels,
but the original ride frames and the ride's segmentation cache (no image pastes). Solution v15, dev cache.
Scored with eval/own_eval.py (tag control_scenA_nopaste, legacy sustained rule).

| run | near person first alarm (conf >= 0.3) | first person label | alarm frames 400-700 m |
|---|---|---|---|
| scenario A with pastes (synth_v15_scenA) | never | never | 0 |
| same radar, no pastes (control) | 443.7 m | 437.0 m | 24 |
| ride (v15_live, frames 0-449) | 444 m | 437 m | 24 |

False alarms at conf >= 0.3: scenario A 41.6 s (phantom r13 130 frames, turnout 2 r2 78 frames); control 0.0 s.

The image side of scenario A, not its added radar tracks, both removes the real near person's alarms and creates all of
its false alarms. The control uses the original ride JPEGs and segmentation, so it cannot separate the pastes from
scenario A's re-encoding and re-segmentation (audit AT1). Mechanism not traced. Scenario B (real near person labelled
from 414 m instead of 437 m) has no control (AT4).

Update (audits AU1-AU2): Scenario A ends before the near person comes inside 400 m, so its alarm window is only 444 -> 400 m (24 frames); re-encoded rides without pastes already alarm it later than that (jpeg20 393 m, dirty lens 392 m), so 'never alarmed' may be a small delay cut off by the scenario's end rather than suppression (audit AU1). The false alarms are different: twelve re-encoded and re-segmented ride packages without pastes show 0 s at >= 0.3, so scenario A's 41.6 s most likely come from the pastes (AU2).
