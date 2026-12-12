"""Step 8: what the rows of a package are called.  python names8.py PACKAGE VARIANT...  -> per variant: class -> rows (alarms at >= 30 %),
from the cached rows of the newest run of that variant (data/cache/rows). Non-person rows only; first / last picture of each alarm name."""
import collections, glob, json, os, sys

from common import CACHE

if __name__ == '__main__':
    pn = sys.argv[1]
    for v in sys.argv[2:]:
        d = max(glob.glob(os.path.join(CACHE, 'rows', v + '-*')), key=os.path.getmtime); n, a, pic = collections.Counter(), collections.Counter(), collections.defaultdict(list)
        for f in glob.glob(os.path.join(d, pn, '*.json')):
            first = int(os.path.basename(f).split('_')[0])
            for k, fr in enumerate(json.load(open(f, encoding='utf-8'))):
                for r in (fr[0] if isinstance(fr, list) else fr['rows']):
                    if r['class'] == 'person': continue
                    n[r['class']] += 1
                    if r['confidence'] >= 0.3: a[r['class']] += 1; pic[r['class']].append((first + k, round(r['range_m'])))
        print(v, {c: f'{n[c]} ({a[c]})' for c in sorted(n)}); print('   alarms:', {c: f'pictures {p[0][0]}-{p[-1][0]}, {min(q[1] for q in p)}-{max(q[1] for q in p)} m' for c, p in pic.items() for p in [sorted(p)]})
