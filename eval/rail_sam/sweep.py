"""python sweep.py IN_DIR LABELS PACKAGE... : a small grid over the switch logic's parameters on per-picture SAM lines (f_<package>.jsonl), final spans scored
like score39.py (tips / clear-end error, within 10 m, spans on no labelled switch). Run on TUNING packages only. Never reads evaluate.py."""
import itertools, json, os, sys
import numpy as np
import rails39 as R, spans_sam as SS

ind, labp = sys.argv[1:3]; LAB = json.load(open(labp, encoding='utf-8')); PK = sys.argv[3:]
F = {p: [json.loads(l) for l in open(os.path.join(ind, 'f_%s.jsonl' % p), encoding='utf-8')] for p in PK}


def final(p):
    A = SS.Acc()
    for fr in F[p]: A.add(fr)
    return A.spans()


def score(p, sp):
    rows = []; used = set()
    for sw in LAB[p]['switches']:
        pa = sw['points_at']; ce = 's1' if pa == 's0' else 's0'; c = [q for q in sp if q['points'] == pa and abs(q[pa] - sw[pa]) <= 40]
        if not c: rows.append(None); continue
        q = min(c, key=lambda q: abs(q[pa] - sw[pa])); used.add(id(q)); te = q[pa] - sw[pa]; ee = q[ce] - sw[ce] if sw.get('score_end', True) else None; rows.append((te, ee))
    zones = [(sw['s0'] - 20, sw['s1'] + 20) for sw in LAB[p]['switches']]
    false = [q for q in sp if id(q) not in used and not any(a <= q[q['points']] <= b for a, b in zones)]
    return rows, false


if __name__ == '__main__':
    grid = json.loads(os.environ['GRID']) if 'GRID' in os.environ else dict(NG=[1, 2], NL=[3, 4, 6], TOUCH=[0.45, 0.8], SLMAX=[1 / 5.0, 1 / 10.0], END=['r39', 'quad'], END_D=[3.5])
    for v in itertools.product(*grid.values()):
        P = dict(zip(grid, v)); R.NG = P['NG']; SS.Acc.N_LOOKS = P['NL']; R.TOUCH = P['TOUCH']; R.SLOPE = (1 / 80.0, P['SLMAX']); SS.END_MODE = P['END']; SS.END_D = P.get('END_D', 3.5)
        found = 0; n = 0; e10 = 0; ne = 0; fl = 0; km = 0; txt = []
        for p in PK:
            rows, false = score(p, final(p)); fl += len(false); km += (F[p][-1]['odo'] - F[p][0]['odo']) / 1000
            for r in rows:
                n += 1
                if r is None: txt.append('-'); continue
                found += 1; ok = abs(r[0]) <= 10 and (r[1] is None or abs(r[1]) <= 10); e10 += ok
                txt.append('%+.0f/%s' % (r[0], '-' if r[1] is None else '%+.0f' % r[1]))
        print(P, 'found %d/%d both-ends<=10m %d false %d (%.1f/km)' % (found, n, e10, fl, fl / max(km, 1e-3)), ' '.join(txt), flush=True)
