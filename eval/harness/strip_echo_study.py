"""Study exp/blur-mark, part 3 (measurement only): the DINOv3 strip detector's unexpected-patch score (its Z, already computed every picture by
variants/dino18.Multi, spec any:c2-8+b2-8@5: term 0 continuity both ways, term 1 before-only, both on the common level ZT = 3) read at each echo's place:
the largest Z of the patch rows within +-1 row of the echo's range (max over the 15 columns, logged by B30_STRIPLOG), max over the two terms.
Echoes and their ranges per picture come from the B30_CROPDIR meta (every 2nd picture, echoes in view from 8 px per m). Rules fixed before any score.
Groups: ride workers (echoes that became 'person'), r2 / r4 (empty switch echoes), r0 (tripod); external: an echo within max(5 m, 3 %) of a package object
= real thing, else an echo in the 'at switch' state = empty switch echo. Never reads evaluate.py.
    $PY strip_echo_study.py STRIPDIR CROPDIR OUT.json"""
import collections, glob, json, os, sys
import numpy as np

ZT, BANDS = 3.0, [(0, 150), (150, 300), (300, 700)]


def auc(pos, neg):
    if not pos or not neg: return None
    p = np.array(pos)[:, None]; q = np.array(neg)[None, :]; return round(float(np.mean((p > q) + 0.5 * (p == q))), 3)


def main(stripdir, cropdir, outp):
    import eval30 as E
    S = {}
    for p in glob.glob(os.path.join(stripdir, '*.jsonl')):
        for l in open(p, encoding='utf-8'):
            d = json.loads(l); S[(d['pk'], d['k'])] = (np.array(d['zc']), np.array(d['Z']))
    recs = []
    for d in sorted(glob.glob(os.path.join(cropdir, '*'))):
        pn = os.path.basename(d); meta = [json.loads(l) for l in open(os.path.join(d, 'meta.jsonl'), encoding='utf-8') if l.strip()]
        became = {m['id'] for m in meta if m['cls'] == 'person'}; pk = None if pn == 'ride' else E.package(pn)
        for m in meta:
            s = S.get((pn, m['k']))
            if s is None: continue
            zc, Z = s; i = int(np.argmin(np.abs(zc - m['z'])))
            if abs(zc[i] - m['z']) > max(5.0, 0.1 * m['z']): continue                     # the echo lies outside the strip
            zt = Z[:, max(0, i - 1):i + 2].max(1)
            if pk is None: grp = 'ride worker' if m['id'] in became else {'r2': 'ride r2', 'r4': 'ride r4', 'r0': 'ride tripod'}.get(m['id'], 'ride other')
            else:
                oz = [(o['cls'], o['z'].get(str(m['k']))) for o in pk['objects']]; hit = [c for c, z in oz if z is not None and abs(m['z'] - z) <= max(5.0, 0.03 * z)]
                grp = f'ext thing ({hit[0]})' if hit else ('ext empty switch' if m['atsw'] else 'ext other')
            recs.append(dict(pk=pn, k=m['k'], id=m['id'], z=m['z'], grp=grp, z0=round(float(zt[0]), 2), z1=round(float(zt[-1]), 2), zmax=round(float(zt.max()), 2)))
    res = dict(ZT=ZT, auc={}, first={}, records=recs)
    for a, b in BANDS:
        for name, P, N in [('ride', lambda r: r['grp'] == 'ride worker', lambda r: r['grp'] in ('ride r2', 'ride r4')),
                           ('external', lambda r: r['grp'].startswith('ext thing'), lambda r: r['grp'] == 'ext empty switch')]:
            R = [r for r in recs if a <= r['z'] < b]
            for t in ['zmax', 'z0', 'z1']:
                pos = [r[t] for r in R if P(r)]; neg = [r[t] for r in R if N(r)]; res['auc'][f'{a}-{b} {name} {t}'] = dict(auc=auc(pos, neg), n_obj=len(pos), n_empty=len(neg))
    by = collections.defaultdict(list)
    for r in recs: by[(r['pk'], r['id'], r['grp'])].append(r)
    for (pn, i, g), rs in sorted(by.items()):
        if g in ('ride other', 'ext other'): continue
        rs.sort(key=lambda r: -r['z']); on = [r for r in rs if r['zmax'] >= ZT]
        # first range from which the score is over ZT on 3 of the next 5 logged pictures (every 2nd picture)
        st = next((r['z'] for j, r in enumerate(rs) if sum(x['zmax'] >= ZT for x in rs[j:j + 5]) >= 3), None)
        res['first'][f'{pn}/{i} {g}'] = dict(n=len(rs), z_from=rs[0]['z'], z_to=rs[-1]['z'], first_any=on[0]['z'] if on else None, first_3of5=st, frac_over=round(len(on) / len(rs), 3),
                                             series=[[r['z'], r['zmax']] for r in rs])
    json.dump(res, open(outp, 'w', encoding='utf-8'), indent=1)
    for k, v in res['auc'].items(): print(k, v)
    for k, v in res['first'].items(): print(k, {x: y for x, y in v.items() if x != 'series'})


if __name__ == '__main__':
    main(*sys.argv[1:4])
