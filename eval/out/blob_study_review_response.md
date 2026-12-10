# Independent review of PR #187: response

Reviewer got the code and the frozen pre-registration, not the conclusions. No finding changes a result.
Fixed (scripts only, tables regenerated and unchanged): 4 (OSDaR join on key), 5 (R4 None candidate), 7 (missing T2/T3 give a fail, not a crash).
Not changed, because the pre-registered run used the code as it is; stated here instead:
1 first update starts the moving statistic at the frame's own shrunk value, not at the prior (ride start only; T1-T3 use tau 0).
2 T? uses the frame's own row count, not the +-0.5 s window sum. 3 all labelled objects (turnouts too) are "other objects" of the
joint assignment, as in every earlier fit. 6 R1/R5 compare with v16, which reproduces 0. 8 S3/S4 use the suite_table definitions
(mean of package means), as for v16's 219.3 / 0.341. 9-10 a filled frame gives no cues (the band is kept but unused), and the
camera-only tracker sees an empty frame. 11 the ride has no frame with < 40 band rows (fewest 139). 12 the env switches default to the
pre-registered values and are for the post-hoc variants. 13 bootstrap rng is created once (deterministic). 14 the pseudo-count 2 in
blob_gate.json is documented in its source field. 15 persistence analysis uses the static horizon for prediction and components alike.
