# Paste realism: dated amendments (appended only; hashes in paste_realism_prereg.FROZEN.txt)

**A1, 2026-12-10 (before any metric was computed; only the subset counts had been seen: the first run gave 69 FIT / 172 HOLD
instances because the quota of section 3 was filled in sha1 order across both splits).** The quota is 30 instances per tier AND
per split (not 40 per tier overall); everything else in section 3 is unchanged. `eval/paste_realism_subset.py` carries the change.

**A2, 2026-12-10 (before any HOLD metric, F1/F2 value, or classifier AUC on a chosen setting; the first 6 of 40 random FIT
candidates had been scored, all with S1(a) AUC 0.98, and then the run was stopped).** Diagnosis on FIT, with the old paste
and with the first renderer: the classifier separates real from pasted persons mainly by the gradient energy and luminance
spread inside the box (real persons are about 1.5x busier than pasted ones of the same size, in every tier; a placebo that
pastes the person's own pixels with no blur also falls short), which the section 5 parameters cannot reproduce; the real frames
carry in-camera edge enhancement that the area downscale of a larger cut-out loses. Two parameters are added to the search space:
contrast gain on the cut-out around its own mean 0.8-1.8 (`contrast`) and local unsharp-mask amount 0-2.5 at sigma 1.0 px
(`sharpen`, restricted to the paste and a 1.5 px margin). Search: the 40 random settings (seed 20261210, now 10 parameters)
are followed by two rounds of coordinate search around the best one (each of the 10 parameters moved by +-20 % of its range, a
move kept if the FIT S1(a) AUC falls); the rest of section 5 (selection by F1/F2 on FIT, one HOLD scoring) is unchanged.

**A3, 2026-12-10 (before any chosen setting, HOLD metric, F1/F2 value; 12 of the A2 candidates had been scored, best FIT S1(a) AUC 0.94, the run was stopped).**
Diagnosis: the paired pastes use cut-outs of persons from OTHER scenarios (other actors, other clothing and light), so the
classifier separates real from pasted persons by clothing colour and contrast, not by compositing artefacts; a whole-crop
downscale of the big persons keeps the real inside / ring gradient ratio (0.59 vs real 0.64), the pastes do not (0.2).
Rule change to section 3 (cut-out pool only): the cut-out is a person of the SAME scenario (same actors, camera, light) taken
at another moment (at least 10 annotated frames away from the target frame), standing and isolated by the same rules, height
>= 40 px and >= the target height, preferring 1.4-8x the target height (else any >= 1x, upscaled with a cubic filter if
exactly needed); instances without such a cut-out are dropped (this removes scenarios where persons never come closer than
their target size; reported). The person-identity overlap of target and cut-out is deliberate and harmless here: no model
is trained, only the compositing is compared. Section 5 search, amended: 40 random settings (seed 20261210) scored by FIT
S1(a) AUC (the 6 parameters of A2 included), then 4 rounds of coordinate search, each round evaluating the 20 moves of
+-(20 %, 10 %, 5 %, 2.5 % of the range by round) on each parameter around the current best and keeping the single best move if
it lowers the AUC. Real-person features are computed once. Everything else is unchanged.

**A4, 2026-12-10 (before any stress-test frame was rendered or segmented; the search finished and the camera-transfer check was run on
the best FIT setting).** (1) The search crashed twice for lack of local disk space and was completed on the GPU server (rounds 2-3 of
A3, resumed from the round-1 best); the result is unchanged by that. (2) Camera transfer, edge width real / paste on the ride's own
persons: 1.00 overall (0.96 for 35-60 px, 1.03 for 60-100 px), inside the 0.8-1.25 band of section 5, so no blur rescale. The inside /
ring gradient ratio is NOT covered by that rule and differs (ride real 0.42, paste 0.74: the contrast gain and sharpening that RailGoerl24
needed make the pastes busier than the ride's own persons). Added to section 7 as a sensitivity variant, reported next to the main
result and not used to choose anything: `ride-neutral` = the chosen settings with `contrast` = 1.0 and `sharpen` = 0, scenes A, F, G only.

**A5, 2026-12-10 (written after the independent review of the code and before the stress results were read; it records deviations the
review found, none changes a number already computed except where stated).**
Deviations from the frozen text, now recorded: (a) `features()` uses a crop enlarged by 40 % (ring 40 %), not 25 %; the pixel
classifier (b) uses 25 %. (b) The cut-out pool of A3 is isolated with the 10 % / 4 px rule, not 30 % / 8 px. (c) The top-3 step of
section 5 was run on FIT as three renders (the best three by FIT AUC, nearly identical neighbours of one setting); the chosen one is
the lowest-AUC setting with pooled F1 and F2 differences <= 0.05 on FIT (`coord3_noise_+`: 0.04 and 0.04); the other two had a pooled
F1 difference of 0.06. (d) The "merge groups under 15 instances" rule was not needed (smallest HOLD group 30). (e) The colour match
works per channel, not on luminance only. (f) The camera-transfer check used ride frames 640-776 and every person-label blob of 20-100
px (not only the labelled tracks), hosts = frame i mod 450 at the blob's image position; its inside/ring gradient ratio is therefore
only indicative, which is why `ride-neutral` stays a sensitivity variant. (g) Study renders: the OLD method was written with cv2 at q90
(as `inject_synth.write_jpg`), the new one with the host's quantisation tables. (h) Stress frames: the new packages use the host's
tables for the whole frame (non-person objects too), the existing old packages were written with q90. To remove this confound a third
package set, `scen{A,F,G}_oldenc` (old paste for persons, same new encoder, same everything else), was added and is reported next to
both; it is the like-for-like old reference. (i) Stress cut-outs are the raw person blob (no 3x3 opening) and near persons (below
about 100 m) are upscaled with a cubic filter, outside the downscale-only regime in which the settings were fitted.
Known defects, not fixed (documented limits): the motion-blur parameter rounds to a 1-px kernel for every value below 1.5 (a no-op;
the search spent a dimension on it); the shadow is clipped by the 6 px canvas padding for persons taller than about 130 px; pastes are
truncated, not rounded, to uint8 (as the old paste); the noise estimate is inflated by host texture; the hold-AUC confidence interval
resamples instances independently (too narrow: scenarios and cut-outs are clusters). F1/F2 of pastes are optimistic by construction
(the cut-out is a same-scenario person segmented by the model that then scores it).
