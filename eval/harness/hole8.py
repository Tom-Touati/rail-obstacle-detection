"""Step 8: how often a thing has a row the highlight can be drawn from, by size.   python hole8.py VARIANT [SPLIT ...]  (HARNESS_SET=real)
Per sequence of the split(s) (default DEV) and size bin (px per metre at the thing): pictures in which it is in view, share with a HOLE row
(id b...) on it (within max(5 m, 3 %)), share with any row on it, share with a row not named 'person' on it (the rows CLIP is run on).
From the cached rows of the newest whole-package run of the variant."""
import collections, glob, json, os, sys

from common import *
from variants.naming import BINS, sbin

if __name__ == '__main__':
    v = sys.argv[1]; splits = sys.argv[2:] or ['DEV']; d = max(glob.glob(os.path.join(CACHE, 'rows', v + '-*')), key=os.path.getmtime); S = subset(); tot = collections.defaultdict(lambda: [0, 0, 0, 0])
    print(f"{'sequence':22s} " + ' '.join(f'{a:.0f}-{b:.0f}'.rjust(16) if b < 1e8 else '80+'.rjust(16) for a, b in BINS) + '    (pictures: hole row / any row / non-person row, %)')
    for q in S['sequences']:
        if q['split'] not in splits: continue
        pk = package(q['package']); o = next(x for x in pk['objects'] if x['name'] == q['object']); rows = {}
        for f in glob.glob(os.path.join(d, q['package'], '*.json')):
            first = int(os.path.basename(f).split('_')[0])
            for k, fr in enumerate(json.load(open(f, encoding='utf-8'))): rows[first + k] = fr[0] if isinstance(fr, list) else fr['rows']
        c = collections.defaultdict(lambda: [0, 0, 0, 0])
        for a, b in q['visible']:
            for k in range(a, b + 1):
                fr = pk['frames'][k]; z = dist(pk, o, fr)
                if z is None or fr['i'] not in rows: continue
                R = on(o, z, rows[fr['i']], 0.0); bn = sbin(pk['f'] / max(z, 1.0)); kind = 'person' if q['class'] == 'person' else 'object'
                for t in (c[bn], tot[(kind, bn)]): t[0] += 1; t[1] += any(r['id'][0] == 'b' for r in R); t[2] += bool(R); t[3] += any(r['class'] != 'person' for r in R)
        print(f"{q['id']:22s} " + ' '.join((f"{c[b][0]:3d}: {100 * c[b][1] // c[b][0]:3d}/{100 * c[b][2] // c[b][0]:3d}/{100 * c[b][3] // c[b][0]:3d}" if c[b][0] else '-').rjust(16) for b in range(len(BINS))))
    for kind in ('object', 'person'): print(f"{'ALL ' + kind:22s} " + ' '.join((f"{tot[(kind, b)][0]:3d}: {100 * tot[(kind, b)][1] // tot[(kind, b)][0]:3d}/{100 * tot[(kind, b)][2] // tot[(kind, b)][0]:3d}/{100 * tot[(kind, b)][3] // tot[(kind, b)][0]:3d}" if tot[(kind, b)][0] else '-').rjust(16) for b in range(len(BINS))))
