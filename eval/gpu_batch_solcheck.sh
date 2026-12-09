#!/bin/bash
# Logged check of the server's solution copies against the pinned commits (audit MA4 / NA4). Run from ~/gpubatch.
#   bash eval/gpu_batch_solcheck.sh <label>     -> one line appended to logs/solcheck.log (and printed)
cd ~/gpubatch
n=$(wc -l < eval/out/tests/solution_manifests.sha256)
if sha256sum -c --quiet eval/out/tests/solution_manifests.sha256 > /dev/null 2>&1; then r="OK ($n files)"; else r="FAIL"; fi
echo "$(date -u +%FT%TZ) [$1] v16 main 7c259728 tree 6e59717; v18 PR106 51c7bf29 tree 36850350; v19 PR167 5f637907 tree 29aca5e0 (+ _nomap/_fakemap): $r" | tee -a logs/solcheck.log
