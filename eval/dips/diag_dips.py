"""Confidence dips of v38e on the ride: which term of the published log-odds fell, and a replay of fixes of the camera term.
Reads only the live run's side log (per row: radar term, camera term 'cam', 'seen' = detectors that hit the track in this picture) and the
hindsight per-object table for the true range (axis only; no number is set on it). Never evaluate.py.
    python eval/dips/diag_dips.py SIDE.jsonl OBJECT_ROWS.csv OUT.json
conf = sigmoid(Lp), Lp follows L = radar + cam (DOWN 0.12, UP 0.6 per picture); sw_safe: no clear-look term and no penalty for a listed echo,
so for the ride's echoes L = radar + cam exactly (checked below)."""
import csv, json, math, sys, collections
import numpy as np
sg = lambda x: 1 / (1 + math.exp(-x))
side, orows, out = sys.argv[1:4]
S = [json.loads(l) for l in open(side, encoding='utf-8')]
R = list(csv.DictReader(open(orows, encoding='utf-8')))
OBJ = {'r3': 'near worker', 'r1': 'far worker', 'r0': 'tripod', 'r2': 'switch-2 echo', 'r4': 'switch-1 echo'}
tr = collections.defaultdict(list)
for r in R: tr[r['object_id']].append(float(r['true_range_m']))
ser = collections.defaultdict(list)
for s in S:
    for r in s['rows']:
        ser[r['id']].append(dict(k=s['index'], conf=r['conf'], cam=r['cam'], rad=r['radar'], seen=r['seen'], pl=r['person'], cls=r['cls']))
for oid in ser:
    for x, z in zip(ser[oid], tr[oid]): x['z'] = z
# echoes in the far crop's band (200-700 m, at most 4 nearest) per picture: did the far crop run on each?
band = collections.defaultdict(list)
for oid, xs in ser.items():
    for x in xs:
        if 200 <= x['z'] <= 700: band[x['k']].append((x['z'], oid))
over = sum(1 for k, v in band.items() if len(v) > 4)
A, UP, DOWN, AH = 0.1, 0.6, 0.12, 0.01

def replay(xs, mode):
    """mode: v38e (replay check) | hold (no hit -> camera term held: 'did not see' is missing evidence) | slow (no hit -> forgotten at A_HOLD 0.01 = 20 s, the
    existing hold rate) | clamp (published confidence never falls while the radar lists the echo)"""
    out = []; Lp = None; cam_f = None; prev = None; best = 0
    for x in xs:
        if mode in ('v38e', 'clamp'): cam = x['cam']
        else:
            if prev is None: cam_f = x['cam']
            else:
                d = x['cam'] - prev
                if x['seen']:
                    tgt = prev + d / A                                     # the picture's own score (running mean inverted)
                    cam_f = cam_f + A * (tgt - cam_f)
                else:
                    cam_f = cam_f if mode == 'hold' else cam_f + (AH / A) * d * (1 if prev == 0 else 1) if False else (cam_f if mode == 'hold' else cam_f - AH * cam_f)
            cam = cam_f
        prev = x['cam']
        L = x['rad'] + cam; Lp = L if Lp is None else Lp + min(UP, max(-DOWN, L - Lp)); p = sg(Lp)
        if Lp is not None and len(out) == 0 and mode != 'v38e': p = x['conf']; Lp = math.log(p / (1 - p))
        if mode == 'clamp': best = max(best, x['conf']); p = best
        out.append(p)
    return np.array(out)

def dips(c, z, thr=0.05):
    """peak -> trough falls of thr or more (a new peak starts after the trough)"""
    D = []; i_pk = 0; i_tr = None
    for i in range(1, len(c)):
        if i_tr is None:
            if c[i] >= c[i_pk]: i_pk = i
            elif c[i_pk] - c[i] >= thr: i_tr = i
        else:
            if c[i] <= c[i_tr]: i_tr = i
            elif c[i] - c[i_tr] >= 0.02 or i == len(c) - 1:
                D.append((i_pk, i_tr)); i_pk = i; i_tr = None
    if i_tr is not None: D.append((i_pk, i_tr))
    return D

def cause(xs, a, b, oid):
    seg = xs[a:b + 1]; dR = seg[-1]['rad'] - seg[0]['rad']; dC = seg[-1]['cam'] - seg[0]['cam']; z = seg[-1]['z']
    unseen = [x for x in seg[1:] if not x['seen']]; fr = len(unseen) / max(1, len(seg) - 1)
    before = collections.Counter(q for x in xs[max(0, a - 15):a + 1] for q in x['seen'])
    if dR < -0.05 and abs(dR) >= abs(dC): return 'radar term fell', dR, dC, fr
    if fr < 0.5: return 'evidence flicker (still seen, weaker score/share)', dR, dC, fr
    zf = [x['z'] for x in seg]
    if before.get('far', 0) and min(zf) < 200 <= max(zf) + 30: return 'hand-over far crop -> whole frame', dR, dC, fr
    if before.get('far', 0) and all(200 <= q <= 700 for q in zf):
        occ = oid == 'r1' and any(q for x in ser['r3'] if seg[0]['k'] <= x['k'] <= seg[-1]['k'] for q in x['seen'])
        return ('occlusion / ownership by the near worker' if occ else 'evidence flicker (far crop looked, no peak)'), dR, dC, fr
    if all(q > 700 for q in zf): return 'nothing looks (beyond 700 m)', dR, dC, fr
    return 'evidence gone (no detector hit; far crop not a looker for it)', dR, dC, fr

res = dict(over4=over, objects={})
for oid in ['r3', 'r1', 'r0', 'r2', 'r4']:
    xs = ser[oid]; c = np.array([x['conf'] for x in xs]); z = np.array([x['z'] for x in xs])
    rep = replay(xs, 'v38e'); err = float(np.max(np.abs(rep - c)))
    o = dict(name=OBJ[oid], replay_err=err, z=z.tolist(), conf=c.tolist(), dips=[], fixes={})
    for a, b in dips(c, z):
        cs, dR, dC, fr = cause(xs, a, b, oid)
        o['dips'].append(dict(z0=round(z[a]), z1=round(z[b]), c0=round(c[a], 3), c1=round(c[b], 3), depth=round(c[a] - c[b], 3), dRad=round(dR, 2), dCam=round(dC, 2), unseen=round(fr, 2), cause=cs,
                              seen_before=dict(collections.Counter(q for x in xs[max(0, a - 15):a + 1] for q in x['seen']))))
    for m in ['v38e', 'hold', 'slow', 'clamp']:
        cc = c if m == 'v38e' else replay(xs, m); dd = dips(cc, z)
        def lasting(th):
            ok = cc >= th; i = len(ok)
            while i > 0 and ok[i - 1]: i -= 1
            return round(float(z[i]), 0) if i < len(ok) else None
        o['fixes'][m] = dict(conf=cc.tolist(), n_dips=len(dd), depth_sum=round(float(sum(cc[a] - cc[b] for a, b in dd)), 3), max_depth=round(float(max([cc[a] - cc[b] for a, b in dd], default=0)), 3),
                             lasting_068=lasting(0.68), lasting_030=lasting(0.30), s_030=round(0.2 * float((cc >= 0.30).sum()), 1), s_050=round(0.2 * float((cc >= 0.50).sum()), 1), s_068=round(0.2 * float((cc >= 0.68).sum()), 1), peak=round(float(cc.max()), 3))
    res['objects'][oid] = o
json.dump(res, open(out, 'w', encoding='utf-8'))
print('pictures with more than 4 echoes in 200-700 m:', over)
for oid, o in res['objects'].items():
    print(f"\n{oid} {o['name']}  replay max err {o['replay_err']:.3f}")
    for d in o['dips']: print('  ', d)
    for m, f in o['fixes'].items(): print('   ', m, {k: v for k, v in f.items() if k != 'conf'})
