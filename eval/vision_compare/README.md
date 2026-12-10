# Vision-model comparison (frozen protocol: `eval/out/vision_compare_prereg.md`)

Nothing here touches `solution/`, `results.csv`, `REPORT.md`, `DECISIONS.md`, `evaluate.py` or `~/rail_explore`.
Hashes of the protocol, manifests and scripts: `PREREG_FROZEN.txt` (check them with `sha256sum -c` from the repo root).

| file | where | what |
|---|---|---|
| `build_manifest.py` | local | (a) deterministic sample: `manifest/images.json`, `probes.json` (shipped), `gt.json` (local only) |
| `package.py` | local | (b) `dist/vision_compare_pkg.tar` (+ `.sha256`): images, manifests, `server/` |
| `server/run_all.sh` | server | (c) own venv, pinned packages, model downloads at pinned revisions, every stage, budget and disk guards |
| `server/run_models.py` | server | one stage = one model; resumable JSONL outputs, latency block |
| `score.py` | local | (d) pre-registered metrics, thresholds fitted on `fit`, pass marks on `test` |
| `fake_outputs.py` | local | dry run only: random outputs in the server formats |
| `oneformer_coco_id2label.ref.json` | local | reference copy of the OneFormer COCO label names (dry run) |

## Commands

Local (Git Bash, repo root). Steps (a) and (b) are already done. Re-running them must reproduce the hashes.
Local CPU smoke test of a stage: `VC_DEVICE=cpu VC_NLAT=2 <python> eval/vision_compare/server/run_models.py --stage depth --pkg <mini pkg> --out <dir> --deadline <epoch> --cap-s 600`.
```
python eval/vision_compare/build_manifest.py
python eval/vision_compare/package.py
```

Copy to the server and start the run (key path from an env var, never hard-coded; IP given at start-up):
```
export SSH_KEY=~/.ssh/<key>.pem  IP=<server ip>
scp -i "$SSH_KEY" eval/vision_compare/dist/vision_compare_pkg.tar ubuntu@$IP:/tmp/
ssh -i "$SSH_KEY" ubuntu@$IP 'mkdir -p ~/vision_compare/pkg && tar xf /tmp/vision_compare_pkg.tar -C ~/vision_compare/pkg && rm /tmp/vision_compare_pkg.tar && nohup bash ~/vision_compare/pkg/server/run_all.sh > ~/vision_compare/run_all.log 2>&1 < /dev/null &'
```
Watch it (`RUN_ALL_FINISHED` is the last line):
```
ssh -i "$SSH_KEY" ubuntu@$IP 'tail -n 20 ~/vision_compare/run_all.log; cat ~/vision_compare/out/stages.txt'
```
Fetch and score:
```
scp -i "$SSH_KEY" ubuntu@$IP:vision_compare/out.tgz eval/vision_compare/
mkdir -p eval/vision_compare/out && tar xzf eval/vision_compare/out.tgz -C eval/vision_compare/out --strip-components=1
python eval/vision_compare/score.py --outputs eval/vision_compare/out --report eval/vision_compare/results
python eval/vision_compare/score.py --outputs eval/vision_compare/out --report eval/vision_compare/results/exclude_pilot_scenes --exclude-pilot-scenes
python eval/vision_compare/score.py --outputs eval/vision_compare/out --report eval/vision_compare/results/include_pilot --include-pilot
```
Each scoring run takes about 2-3 min on the laptop.

Knobs (environment variables of `run_all.sh`): `BUDGET_S` (default 9000 s = 2.5 h, install included),
`DISK_CAP_GB` (40), `RESERVE_GB` (30 GB of free disk kept for fix tests), `ONLY="rtdetr depth"` (rerun a subset; a
rerun skips items already written). A stage that fails is logged in `out/log_<stage>.txt` and `out/<stage>.meta.json`
and the next stage starts. Fixing a load problem and rerunning that stage is a logged deviation, not a protocol change.

Dry run (done; numbers are random):
```
python eval/vision_compare/fake_outputs.py <scratch dir>
python eval/vision_compare/score.py --outputs <scratch dir> --report eval/vision_compare/results_dryrun --dry-run
```
