# N1 plan: shadow check, and N9: one body, two echoes (frozen before the first run of the changed code)

**Question N1.** A nearer object's body is sometimes handed to a radar echo behind it and raises that echo to an alarm. Can the camera evidence of the farther
echo be limited when a nearer object already explains the image blob, without losing alarms on true objects behind others?
**Question N9 (added by the coordinator).** The mirror case: one body, two echoes, and the empty echo in front of it wins by foot row only.

**Data.** Existing frames and masks, whole-frame part (crop scores need the GPU). Ten variants, each an existing scene plus one false echo behind a person
(`eval/n1/make_variants.py`; the echo copies the dropouts and range noise of a real track). DEV: A +20 m, A +60 m, G +100 m, G +80 m, E +120 m. CHECK (other scenes):
F +40 m, F +100 m, B +80 m, B +30 m, I +60 m. In B the person in front has no radar track at all. SHA-256 of radar and label files: b3bd56c3...
**Deciding number.** Seconds of alarm (confidence >= 0.3) on the added false echo.
**No loss.** A true object that stands behind another must keep its first steady alarm (4 of 5 frames) within 10 % and its alarm time inside 200 m within 1 s.
Some true objects are today alarmed only by somebody else's body. So there is a reference run ("perfect shadow check"): the true paste positions are used to remove every
credit that belongs to another body. An alarm that the perfect check loses too is a borrowed alarm: listed, not counted as a loss.
**Pass N1.** CHECK seconds at least halved and no loss in DEV, CHECK or scenes A-J. The ride (two persons, tripod, switch 2) is report-only and never chooses.
**Pass N9.** Wrong credits to the echo in front of the body at least halved, no loss (scene I's child included).
**Iterations.** At most 6, chosen on DEV only. CHECK is read once per iteration for the log but never chooses. One wider check on scenes A-J at the end.
`evaluate.py` is not read or run.

## Amendment 1 (after N1 iteration 1 on DEV, before any run on the new variants)
N9 needs cases with the false echo in FRONT of the body. Six variants: DEV9: A -60 m, E -50 m, G -30 m; CHECK9: F -50 m, B -40 m, I -50 m (the child). Same echo copy, same
no-loss rule (the person's own alarm must stay), plus the share of credits that go to a wrong object (truth = paste position). N1 and N9 are separate switches.
