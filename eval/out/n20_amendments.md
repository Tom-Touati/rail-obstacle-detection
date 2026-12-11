# N20 amendments

## A1, 2026-12-11 04:50, before the first real training run and before any CHECK score
1. **N2's DINOv2 + v25, simple average, is its own candidate** (asked for by the coordinator). DEV at 1 in 1000: v25 63 %, N2's DINOv2 61 %, the average 76 %. It needs no training. Its rule on CHECK is the plan's pass rule: at least +10 points over v25 and an interval above 0.
   Two results are read, so two chances to pass: the plan's deciding number stays the new network's; the two combinations are reported as secondary passes.
2. Clear ride places get their own line at the same level, and also at a level set without the ride.
3. Windows on the ride's own track (report only): the far figures are in every such view, so their projected bodies are blanked when the score is read, instead of dropping the window.
4. The first CHECK file was cut off while it was being written and was built again with the same seed. No score had been read.
   In OSDaR23 sequences the alternation "on the track / beside it" could stop when no on-track place was free (13, 19); every 40th try now takes the other side. Sequence 19 has no annotated track and gives no clear place.

## A2, 2026-12-11 05:27, after the DEV scores of iterations 1-3, before iteration 4
- Seen on DEV (56 tiles opened): of the 24 lowest persons about 14 are half hidden behind trunks and dark leaves or not visible to the eye, about 6 are plain dark figures just below the level, the rest are blurred or at the picture edge. Fence posts, trunks, a lantern post and mirrored picture edges fire on clear places; person-shaped empty pastes fire on the track.
- Iteration 4, the last one: ResNet-18 of iteration 2 trained on with DINOv2 (iteration 3) as teacher; empty pastes weighted 2, rail and pasted objects 1.5.
- Choice on DEV: highest mean of the shares at 1, 5 and 10 in 1000, network alone. Differences up to 2 points go to the network with fewer parameters.

## A3, 2026-12-11 05:43, choice made on DEV, before any CHECK score
- Mean of the shares at 1 / 5 / 10 in 1000: CNN from scratch 87.2, ResNet-18 89.4, DINOv2 with 4 trained blocks 91.8, **ResNet-18 distilled from it 90.1**. Within 2 points of the best and with an eighth of its parameters: iteration 4 is the deciding network.
- SHA-256 of its weights c982c5f339cbb588227499798b1c2f535fc085e2f228d15a337b51645e90ece5, of the calibration ca36c16f9c421b70de3bc33352d5c12fe070551a76d5f89c42a0bfe8ff402b34.
- CHECK is read in one go: v25, N2's DINOv2, iteration 4 and the averages decide as planned; iterations 1-3 are printed beside them and decide nothing. No clear place was dropped: the 41 places flagged in the full-size pictures were all switch lanterns, containers or cars.
