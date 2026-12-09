# Vision comparison: dated deviations from the frozen pre-registration

The pre-registration (`eval/out/vision_compare_prereg.md`) names its own section 11 for deviations. They are kept in
this separate file instead, so that the frozen file and its SHA-256 in `eval/vision_compare/PREREG_FROZEN.txt` stay
unchanged (audit WA4). Section 11 of the frozen file is therefore not updated.

- 2026-12-09 14:22 (server clock 12:22 UTC): the packaged scripts had Windows (CRLF) line endings and run_all.sh failed
  to start. In the server copy the line endings of the 5 text files of these types (*.sh, *.py, *.txt, *.json, *.cfg)
  were converted to LF with `sed -i 's/\r$//'` (remove a carriage return at line end). No model had run. Checked
  (audit WA2): after removing carriage returns from the packaged files, their SHA-256 values equal those of the server
  files, so no content changed. The local files and the frozen hashes are unchanged (they hash the CRLF versions).
- 2026-12-09 14:26 local (12:26 UTC), while the GPU run was installing packages and before any result existed (audit WA5): the frozen text is inconsistent. Section 9 (line 202) says a
  candidate passes if (P1 or P2) and P3 and P4; the verdict list (line 238) says that if P1 fails and only P2 holds the
  verdict is PROVISIONAL. The stricter reading at line 238 applies: P2 alone gives PROVISIONAL, never PASS.
- 2026-12-09 14:26 local (12:26 UTC), same time and condition (audit WA3): the scenario-excluded report (dropping every scenario the pilot
  touched; 73 % of test images come from such scenarios) does not enter the verdict under the frozen rule. It will be
  shown next to the main verdict in the results note, and any candidate whose main-report pass does not also hold on
  the scenario-excluded small-person set will be labelled as such. This adds reporting; it does not change a verdict.
- 2026-12-09 14:26 local (audit WA1): `.gitattributes` marks eval/vision_compare/**, this pre-registration and runs/** as `-text`,
  so a fresh clone reproduces the frozen bytes and the hash check.

- Server-side SHA-256 after the line-ending conversion (audit XA2), equal to the CR-stripped packaged files:
  b04b3482054ab3162cb24e90de92f2891fa10e8971776af47bb5ce489b941f55 manifest/images.json;
  53ffcec1542c77339ae0d2adc5305ff300064bd40b3306ab36d2640542b9ff6a manifest/probes.json;
  73b8820c6302603f82eac1e05365e811924095b4de4c2cde1e3637d5a234a2ec server/requirements.txt;
  b0f8535828797676782c9135ec656df99f2b741eb55b88d0de0e7469fae02de1 server/run_all.sh;
  d35174566186062586d67f9256f2e53479aa07f3671ee69ea2d1bf335cf29109 server/run_models.py.
- Two hashed files are not committed and fail the check on a fresh clone: the 547 MB package tar
  (eval/vision_compare/dist/, GitHub's 100 MB limit) and manifest/gt.json (27 MB of external-dataset ground truth).
  A fresh clone verifies the other 13 entries; the two are checked locally (audits XA1, PR 141 review). Clone check:
  `grep -v '^#' eval/vision_compare/PREREG_FROZEN.txt | grep -v -e 'gt.json' -e 'dist/' | sha256sum -c`.
