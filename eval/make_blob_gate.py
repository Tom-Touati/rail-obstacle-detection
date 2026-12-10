"""Prepared artefact solution_v22/blob_gate.json (prereg section 4, D4): per tier of a 1.7 m person's pixel height,
p1 = share of external real persons whose query shows a blob (any blob: thing; person-labelled: person), and pi0 = the same
share on external clear-track queries. From the external samples of the cue refit (PR #186, corrected fit v21b:
eval/out/cue_refit_samples_v21b.json.gz; H1 = 6,029 RailGoerl24 on-band persons, native frames and 2x2..4x4 scale mosaics;
H0 = RailGoerl24 + OSDaR23 clear track). No ride data. Pseudo-count 2 toward the pooled rate of the tier group, so a cell
with few samples does not give 0.
    python eval/make_blob_gate.py
"""
import gzip, json, os
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
S = json.load(gzip.open(os.path.join(PKG, 'eval', 'out', 'cue_refit_samples_v21b.json.gz'), 'rt'))
out = {'tiers': [0.0, 10.0, 13.0, 16.0, 20.0, 25.0, 30.0, 45.0], 'p1_thing': [], 'p1_person': [], 'pi0_thing': [], 'pi0_person': [],
       'n1': [], 'n0': [], 'source': 'eval/make_blob_gate.py from eval/out/cue_refit_samples_v21b.json.gz (external RailGoerl24 + OSDaR23 only; '
       'no ride data); share of queries with a blob (thing: any blob, person: person-labelled blob); pseudo-count 2 toward the pool of all tiers >= 3'}
def share(rows, kind):
    if not rows:
        return None
    return sum(1 for r in rows if (not r['cell'].startswith('none') if kind == 'thing' else r['cell'].startswith('person'))) 
for t in range(8):
    r1 = [s for s in S if s['h'] == 1 and s['t'] == t]; r0 = [s for s in S if s['h'] == 0 and s['t'] == t]
    out['n1'].append(len(r1)); out['n0'].append(len(r0))
    for kind in ('thing', 'person'):
        for h, rows, key in ((1, r1, 'p1_'), (0, r0, 'pi0_')):
            pool = [s for s in S if s['h'] == h and s['t'] >= 3]
            pk = share(pool, kind) / len(pool)
            k = share(rows, kind) or 0
            out[key + kind].append(round((k + 2 * pk) / (len(rows) + 2), 5))
json.dump(out, open(os.path.join(PKG, 'solution_v22', 'blob_gate.json'), 'w', encoding='utf-8'), indent=1)
print(json.dumps(out, indent=1))
