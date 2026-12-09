# Cue likelihood-ratio fit

eval/fit_cue_llr.py: H0 original frames 0-449 random ranges (labelled objects +-30 m excluded); H1 eval/synth/fit pastes (near-person cut-outs). shrinkage to the pooled distribution (20 pseudo-counts), clip +-3.

## tier 0: person 0-10.0 px (> 791 m); n H0 = 114, n H1 = 17

blob seen: pastes 0.06 (n 17), real persons 0.00 (n 248, 95 % -0.00-0.02); H1 recalibrated to the real rate

| cell | H0 share | H1 share | llr |
|---|---|---|---|
| none|na | 1.000 | 0.941 | -0.02 |
| thing|na | 0.000 | 0.059 | +0.00 |

width: na +0.00, normal +0.00, wide +0.50, very_wide +0.00

- H1 original colour: n 6, person blob 0.00, any blob 0.00
- H1 colour-shifted: n 11, person blob 0.00, any blob 0.09

## tier 1: person 10-13.0 px (609-791 m); n H0 = 135, n H1 = 28

blob seen: pastes 0.00 (n 28), real persons 0.00 (n 217, 95 % 0.00-0.02); H1 recalibrated to the real rate

| cell | H0 share | H1 share | llr |
|---|---|---|---|
| none|na | 1.000 | 1.000 | -0.01 |

width: na +0.00, normal -0.15, wide -0.28, very_wide +0.00

- H1 original colour: n 10, person blob 0.00, any blob 0.00
- H1 colour-shifted: n 18, person blob 0.00, any blob 0.00

## tier 2: person 13-16.0 px (495-609 m); n H0 = 101, n H1 = 34

blob seen: pastes 0.03 (n 34), real persons 0.00 (n 136, 95 % 0.00-0.03); H1 recalibrated to the real rate

| cell | H0 share | H1 share | llr |
|---|---|---|---|
| none|na | 1.000 | 0.971 | -0.01 |
| thing|na | 0.000 | 0.029 | +0.00 |

width: na +0.00, normal -0.18, wide -0.51, very_wide +0.00

- H1 original colour: n 21, person blob 0.00, any blob 0.00
- H1 colour-shifted: n 13, person blob 0.00, any blob 0.08

## tier 3: person 16-20.0 px (396-495 m); n H0 = 136, n H1 = 29

blob seen: pastes 0.38 (n 29), real persons 0.06 (n 119, 95 % 0.03-0.12); H1 recalibrated to the real rate

| cell | H0 share | H1 share | llr |
|---|---|---|---|
| none|na | 1.000 | 0.621 | -0.07 |
| thing|na | 0.000 | 0.207 | +1.96 |
| person|na | 0.000 | 0.172 | +1.95 |

width: na +0.00, normal +0.16, wide -0.78, very_wide +0.00

- H1 original colour: n 17, person blob 0.24, any blob 0.35
- H1 colour-shifted: n 12, person blob 0.08, any blob 0.42

## tier 4: person 20-25.0 px (317-396 m); n H0 = 148, n H1 = 27

blob seen: pastes 0.70 (n 27), real persons 0.33 (n 141, 95 % 0.25-0.41); H1 recalibrated to the real rate

| cell | H0 share | H1 share | llr |
|---|---|---|---|
| none|na | 0.993 | 0.296 | -0.26 |
| none|lo | 0.007 | 0.000 | +0.00 |
| thing|na | 0.000 | 0.407 | +2.89 |
| person|na | 0.000 | 0.296 | +2.87 |

width: na +0.00, normal -0.04, wide +0.01, very_wide +0.00

- H1 original colour: n 17, person blob 0.29, any blob 0.65
- H1 colour-shifted: n 10, person blob 0.30, any blob 0.80

## tier 5: person 25-30.0 px (264-317 m); n H0 = 128, n H1 = 26

blob seen: pastes 0.54 (n 26), real persons 0.56 (n 66, 95 % 0.44-0.67); H1 recalibrated to the real rate

| cell | H0 share | H1 share | llr |
|---|---|---|---|
| none|na | 0.922 | 0.462 | -0.41 |
| none|lo | 0.078 | 0.000 | -0.98 |
| thing|na | 0.000 | 0.115 | +3.00 |
| person|na | 0.000 | 0.423 | +3.00 |

width: na +0.00, normal -0.10, wide +0.22, very_wide +0.00

- H1 original colour: n 9, person blob 0.33, any blob 0.33
- H1 colour-shifted: n 17, person blob 0.47, any blob 0.65

## tier 6: person 30-45.0 px (176-264 m); n H0 = 250, n H1 = 51

blob seen: pastes 0.59 (n 51), real persons 0.83 (n 111, 95 % 0.75-0.89); H1 recalibrated to the real rate

| cell | H0 share | H1 share | llr |
|---|---|---|---|
| none|na | 0.608 | 0.275 | -0.94 |
| none|lo | 0.392 | 0.137 | -1.04 |
| thing|na | 0.000 | 0.059 | +3.00 |
| person|na | 0.000 | 0.412 | +3.00 |
| person|lo | 0.000 | 0.118 | +3.00 |

width: na +0.00, normal -0.02, wide +0.03, very_wide +0.00

- H1 original colour: n 21, person blob 0.76, any blob 0.76
- H1 colour-shifted: n 30, person blob 0.37, any blob 0.47

## tier 7: person 45-inf px (< 176 m); n H0 = 1424, n H1 = 238

blob seen: pastes 0.83 (n 238), real persons 0.93 (n 264, 95 % 0.89-0.95); H1 recalibrated to the real rate

| cell | H0 share | H1 share | llr |
|---|---|---|---|
| none|na | 0.011 | 0.017 | -0.41 |
| none|lo | 0.989 | 0.155 | -2.05 |
| thing|na | 0.000 | 0.008 | +0.00 |
| thing|lo | 0.000 | 0.013 | +3.00 |
| person|na | 0.000 | 0.050 | +3.00 |
| person|lo | 0.000 | 0.756 | +3.00 |

width: na +0.00, normal +0.02, wide +0.25, very_wide -1.06

- H1 original colour: n 119, person blob 0.88, any blob 0.89
- H1 colour-shifted: n 119, person blob 0.73, any blob 0.76

kappa = 0.150 (lag-1 autocorrelation of per-frame llr on H0 sequences rho = 0.975 (n pairs 26558))
