# Paste realism: results (protocol: eval/out/paste_realism_prereg.md, amendments A1-A5)

Data: RailGoerl24 (CC0) real standing persons with a same-scene host frame; 154 FIT / 180 HOLD instances (150 / 178 rendered), tiers
(box height px, `confidence.TIERS`) 2-7 in HOLD plus 5 in tier 1; **tiers 0-1 (under 13 px, ranges beyond about 500 m) are almost absent from
real data** (RailGoerl24's persons are never that small; OSDaR23 has 9 persons under 16 px), so the far tiers are extrapolation.
OSDaR23 (CC BY-SA 3.0 de sensor data, annotations CC0; version 1.2.0, 45 sequences; source https://data.fid-move.de/dataset/osdar23,
DOI 10.57806/9mv146r0): the scripted download from the server is refused by the host's proof-of-work bot check (not bypassed);
the 11 already-extracted ten-frame sequences kept outside the repository were re-prepared (25 MB) and re-segmented; 241 real persons
(occlusion 0-25 %, not clipped) give the unpaired reference rates in `osdar_real_rates.md`.

## Chosen setting (search: 40 random + 4 coordinate rounds on FIT, then the F1/F2 selection on FIT)
feather 0.023 px, opacity cap 0.929, optical blur s0 0.561 px, range blur sr 0.551 (sigma = sqrt(s0^2 + (sr*30/h)^2)), motion 1.447 (a no-op, see A5),
noise 0.436 x host sigma, colour match 0.333, shadow 0.027, contrast gain 1.403, unsharp 1.984 at sigma 1 px.
Plain reading: nearly opaque (about 0.93), almost no extra edge feathering, a small optical blur, host-matched grain, and a clear
contrast / edge-enhancement boost (real RailGoerl24 persons carry about 1.5x the gradient energy of a downscaled, plainly pasted person).

## Statistical realism (HOLD, classifier trained on FIT, AUC real vs paste; 0.5 = cannot tell)
| method | gradient-boosted features AUC (95 % CI) | pixel high-pass logistic AUC (95 % CI) | FIT cross-validated (gb / lr) |
|---|---|---|---|
| old paste (opaque, sigma 0.6, q90) | **0.915** (0.879-0.945) | 0.577 (0.533-0.630) | 0.922 / 0.657 |
| chosen realistic paste | **0.656** (0.609-0.713) | 0.607 (0.565-0.654) | 0.611 / 0.754 |
Acceptance S (both <= 0.60): **not met** (0.656 and 0.607). The old paste was easy to tell from a real person with hand features
(0.92); the new one is much closer but not at chance. The remaining giveaway is mainly JPEG blockiness inside the box (real 2.70, new 0.30),
a re-encoding artefact. (The CI resamples instances independently, so it is too narrow.)

Per-feature HOLD means (real / old / new): gradient inside box 143 / 105 / 136; laplacian noise inside 44 / 28 / 44; inside-ring gradient log-ratio
0.55 / 0.24 / 0.46; luminance-std ratio 0.30 / 0.08 / 0.24; edge width 2.76 / 3.05 / 2.83; saturation diff 11.6 / 12.5 / 12.4; blockiness 2.70 / 0.57 / 0.30.

## Functional realism (HOLD, Mask2Former Swin-L Vistas on the paired image, same camera.py person labels)
Person-label rate F1 (person pixels on >= 50 % of the box rows) and blob rate F2 (person-label component, IoU >= 0.3), real vs paste, 95 % Wilson intervals in `func_*_HOLD.json`:
| tier group | n | F1 real | F1 old | F1 new | F2 real | F2 old | F2 new |
|---|---|---|---|---|---|---|---|
| 0-2 (< 16 px) | 30 | 0.37 | 0.47 | 0.23 | 0.30 | 0.40 | 0.23 |
| 3-4 (16-25 px) | 59 | 0.47 | 0.54 | 0.59 | 0.47 | 0.53 | 0.58 |
| 5-7 (>= 25 px) | 89 | 0.84 | 0.87 | 0.85 | 0.84 | 0.84 | 0.87 |
| all | 178 | 0.64 | 0.69 | 0.66 | 0.63 | 0.66 | 0.66 |
Acceptance F (pooled within 0.05; each group within 0.12): new pooled 0.02 / 0.03 passes; group 0-2 differs by 0.14 (F1) and 0.07 (F2), group 3-4 by 0.12 and 0.11:
**F1 fails in group 0-2 (n = 30, interval wide)**. The old paste also passes the pooled test (0.05 / 0.03) and all groups (0.10 / 0.07 / 0.03 for F1).
So by the segmenter's person label the old pastes were already about as visible as real people in these scenes; their optimism, where it exists,
is in how they look (AUC), not in the label rate. On FIT (before selection) the old paste was too hard at 16-25 px (0.28 vs real 0.45) and the new one too (0.25).
OSDaR23 real persons: F1 0.72, F2 0.56 overall (tiers 5-7: 0.72 / 0.58; tiers 0-2: n = 9).

## Camera transfer (ride camera, section 5)
Edge width real / paste on the ride's own persons: 1.00 (35-60 px 0.96, 60-100 px 1.03), inside the 0.8-1.25 band, so no blur rescale.
Inside/ring gradient ratio: ride real 0.42, paste 0.74 (indicative only, A5 f): on the ride camera the contrast / unsharp boost makes pastes busier than the ride's persons.
