# v26 pre-registration, amendment 2 (2026-12-11): anchored track model (A1), curves, geometry test against F1

Written and hash-frozen before any number of the anchored model is computed. Part A (`v26_prereg.md`) and amendment 1 are not edited; the F1-based
model remains the comparison. The idea is the coordinator's (user's) prototype `runs/v26/proto_anchor*.py`: near the train the track can only be under the train, so lateral offset
x0 and heading theta are installation constants; the centre is x(Z) = x0 + theta Z + k Z^2 / 2 with only the curvature free per frame. I use my own code
(`solution_v26/railaxis.py`, model `anchor`), not the prototype's.

## Model A1
* **Constants** x0, theta: robust least squares (weights 1 / sqrt(1 + (r / 0.08 m)^2), 10 iterations) of the lateral centre (m) of the single-track rows (run width 0.8-1.2 of the expected band, rows with Z <= 120 m)
  with a free curvature per frame, on clear frames. Ride: frames 0-449, every 10th (the same label-free span as other constants), `solution_v26/anchor.json`. RailGoerl24 / OSDaR23:
  one pair per scenario / sequence from its own `S`-labelled frames of the by-eye label files (HR / HO; the DEV / CHECK frames of the geometry test are other frames), stored in the test, not in the solution.
* **Curvature.** Two free curvatures per frame: k0 for Z < 60 m, k1 for Z >= 60 m (the curve may start inside the view; continuity of position and heading at 60 m). Each from a grid of 161 values in +-1/150 m^-1,
  k0 scored on rows Z < 60 m, then k1 scored on rows Z >= 60 m given k0. Score per candidate = edge term + coverage term - change penalty: edge term = share of rows where an expected outer edge sits on a mask border (mask inside just inside the edge, no mask just outside), both edges summed; coverage term = mean seen share inside the expected band;
  penalty = W_DK |k - k_prior| for k0 (k_prior = carried k0, shifted by nothing; first frame: the INS prior), W_DK |k1 - k0| for k1; the carried k0 may change by at most MAX_DK per frame (coordinator's prototype: 1/60000) -- on the first frame without history the limit is lifted and the INS prior is used.
  **INS prior** (optional input): k_ins = yaw rate / speed from the heading change over the last 2 s; blended with the carried k0 as a second penalty W_INS |k0 - k_ins|.
* **Uncertainty instead of blobs.** Rows beyond the far end of the supported fit (where the running edge match over 15 rows falls below 0.5) are marked "unsupported" and are not judged (never a blob); the supported range is reported.
* **Starting values (set by me, to be set on DEV):** W_EDGE = 1, W_COV = 1, W_DK = 2 / (1/500), W_INS = 0.5 W_DK, MAX_DK = 1/60000. DEV grid, once: W_COV in {0.5, 1, 2} x W_DK-scale in {0.5, 1, 2}; the setting with the lowest S_DEV (single and carried mean) is used; CHECK run once.

## Tests (the frozen part A frames, damage, seeds and measure are reused unchanged)
1. **Geometry test A1 vs F1** (part A, P1-P4, modes single and carried): A1 is accepted if S_DEV(single) <= 0.9 x S_DEV(F1 single) **or** (A1 single p90 <= 15 / 15 / 40 cm at 20 / 40 / 80 m for every kind) and S_DEV(carried) <= 1.05 x S_DEV(F1 carried); then CHECK once with the same rule.
2. **Curve test (new, synthetic, true curvature known):** each clear test frame's mask is bent: every row's mask is shifted sideways by f (k_s Z^2 / 2) / Z px (centred on the undamaged fit) for k_s in {+-1/800, +-1/400, +-1/250} (6 bends); error = lateral centre of the fit minus (undamaged fit + the applied offset) in cm at 20, 40, 80 m. Target p90 <= 15 / 15 / 40 cm for |k_s| <= 1/400, reported for the rest. Single mode (no history, no INS prior) and, for the ride, carried mode (state of the unbent previous frames, k carried straight).
3. **Natural curves, looked at only:** RailGoerl24 / OSDaR23 frames of the by-eye label sets and ride frames 737-775 with the INS prior; grid, no pass mark.
Limits: bends and damage are synthetic masks; one labeller; the ride's persons are never scored here.
