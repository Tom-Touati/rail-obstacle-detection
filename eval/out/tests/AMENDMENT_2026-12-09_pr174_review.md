# Amendment 2026-12-09: privacy redaction after the PR #174 review (finding 1)

Written after every test in this batch was run and scored. Changes no measurement, result, verdict or pass mark.

Two hashed files contained the local Windows user name in absolute paths. They were edited:

| file | change | old sha256 (superseded) | new sha256 |
|---|---|---|---|
| `eval/tests/ride_harness.py` | line 15: the hard-coded main-folder path became `os.environ.get('TESTS_MAIN', ROOT)` (env var, default this checkout). Behaviour is unchanged when `TESTS_MAIN` points at the data folder (as during the runs, where the default was that folder). | `0876274b94620fd5efe2bfbb487d0afaf58ba5ce735ddd0320b07c129395f73c` | `04ba3f67e73f90aaf82c2a630528953dd9b2da417a70c568ec173023116dadda` |
| `eval/out/tests/B3_run.log` | the user name in paths replaced by `<user>` (9 places); nothing else changed | `782315ad591dd03bb82ecdc7edcec34161150423fd15ec8904ccd41f479c0691` | `a18d2558c5c1ea3bc31843db69dd503f647205ca27021712c26ae022a13d65ce` |

`PREREG_FROZEN.txt` now lists the new harness hash; the old one stays there as a comment line marked superseded
(GNU `sha256sum -c` skips lines starting with #). The B3 run log was never in `PREREG_FROZEN.txt`; its old hash
is quoted in `B3_results.md`, which now points here. A grep of the branch for the user name and for
`C:\Users` paths finds no other hit.

To rerun a ride test from a worktree without the data links: set `TESTS_MAIN` to the folder holding the ride data.
