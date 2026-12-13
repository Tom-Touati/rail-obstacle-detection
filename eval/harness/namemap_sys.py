"""'Name verify' in the system: two row stores of eval30.py side by side (v36b against v39b / v39c).
    python namemap_sys.py ROWS_A ROWS_B [package ...]
Per package: pictures whose rows are identical (side data ignored); per labelled place (namemap.places; a row within max(5 m, 3 %)) the pictures by class in A and in B,
with the ranges of the classes that differ; the largest confidence difference of a matched row; what the name map did in B (votes asked / refused / swapped, from the
rows' side data). Labels are hindsight labels of development data. Never reads evaluate.py."""
import collections, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import package, load
import namemap as NM

strip = lambda rows: [{k: v for k, v in r.items() if not k.startswith('_')} for r in rows]


def main(da, db, only):
    names = sorted(f[:-5] for f in os.listdir(db) if f.endswith('.json') and '@' not in f and not f.startswith(('log', 'timing')))
    tot = collections.Counter()
    for nm in names:
        if (only and nm not in only) or not os.path.exists(os.path.join(da, nm + '.json')): continue
        A = load(os.path.join(da, nm + '.json'))['rows']; B = load(os.path.join(db, nm + '.json'))['rows']; base = nm.split('~')[0]; pk = package(base); PL = NM.places(base, pk) if base in NM.PK else []
        same = sum(json.dumps(strip(a), sort_keys=True) == json.dumps(strip(b), sort_keys=True) for a, b in zip(A, B)); CA = collections.defaultdict(list); CB = collections.defaultdict(list); dc = 0.0; ref = {}
        for f in pk['frames']:
            if f['i'] >= min(len(A), len(B)): break
            for R, C in ((A[f['i']], CA), (B[f['i']], CB)):
                for r in R:
                    best = None
                    for name, kind, cls, lat, h, w, zf in PL:
                        z = zf(f)
                        if z is None or kind == 'clear' or (kind == 'ghost' and '~g' not in nm): continue
                        if abs(z - r['range_m']) <= max(5.0, 0.03 * z) and (best is None or abs(z - r['range_m']) < best[0]): best = (abs(z - r['range_m']), name)
                    C[(best[1] if best else 'nothing labelled', r['class'])].append(r['range_m'])
                    if R is B[f['i']] and isinstance(r.get('_ctx'), dict) and r['_ctx'].get('nmap'): ref[r['id']] = r['_ctx']['nmap']
            ia = {r['id']: r for r in A[f['i']]}
            for r in B[f['i']]:
                if r['id'] in ia: dc = max(dc, abs(r['confidence'] - ia[r['id']]['confidence']))
        diff = sorted(k for k in set(CA) | set(CB) if len(CA.get(k, [])) != len(CB.get(k, [])))
        print(f"{nm}: {same} of {min(len(A), len(B))} pictures identical; largest confidence difference of a row {dc:.3f}; name map in B (track: votes refused, last refused name, became): {ref if ref else 'no vote refused'}")
        for k in diff:
            a, b = CA.get(k, []), CB.get(k, []); rg = lambda v: f'{len(v)} pictures' + (f' ({min(v):.0f}-{max(v):.0f} m)' if v else '')
            print(f"     {k[0]} as '{k[1]}': A {rg(a)} -> B {rg(b)}"); tot[(k[0].split('_')[-1] if nm != 'ride' else k[0], k[1], 'A')] += len(a); tot[(k[0].split('_')[-1] if nm != 'ride' else k[0], k[1], 'B')] += len(b)


if __name__ == '__main__': main(sys.argv[1], sys.argv[2], sys.argv[3:])
