"""stages42: per-stage ms (median / p95) of live side.jsonl files, side by side.   python stages42.py NAME=side.jsonl ..."""
import collections, json, sys

import numpy as np

T = {}
for a in sys.argv[1:]:
    n, p = a.split('=', 1); M = collections.defaultdict(list)
    for l in open(p, encoding='utf-8'):
        ms = json.loads(l).get('ms') or {}
        for k, v in ms.items():
            if isinstance(v, (int, float)): M[k].append(v)
    T[n] = M
keys = sorted({k for M in T.values() for k in M}, key=lambda k: -max(np.median(M[k]) if k in M else 0 for M in T.values()))
print('| stage | ' + ' | '.join(f'{n} n / median / p95' for n in T) + ' |'); print('|---|' + '---|' * len(T))
for k in keys:
    print(f'| {k} | ' + ' | '.join((f'{len(M[k])} / {np.median(M[k]):.1f} / {np.quantile(M[k], 0.95):.1f}' if k in M else '-') for M in T.values()) + ' |')
