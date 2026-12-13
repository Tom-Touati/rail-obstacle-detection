"""User's gap-filled area ratio (area40.py FILL=1, rows to 600 m, 15 m slabs) vs the unfilled area ratio (same, FILL=0) vs the band width ratio
(span_d0 logs): jump rule in its fixed form (runs/night2/r_rails/jump_rule.py numbers: cell 2.5, J 0.15, STEP 5, T 0.12, BACK 15, end = back
under 1+T) and the peak rule (peak_rule.py numbers: cell 2.5, T 0.12, P 0.08, GAP 20, region 10-150 m; also 200 m cap, POST-HOC).
Nothing tuned. Both read rows to 600 m (SpanMap EDGES 150 / 600).
python filled_rules.py <fill dir> <nofill dir> <width dir> <labels json> <out json>"""
import json, sys, os, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'variants')); import span38
FD, ND, WD, LABP, OUTP = sys.argv[1:6]; LAB = json.load(open(LABP, encoding='utf-8')); ZMAX = 600.0; CELL = 2.5
TUNE = ['ride', 'x_rg13_A', 'x_rg05a_A', 'x_rg55_A']; VAL = ['x_rg48_A', 'x_rg54_A', 'x_rg46_A', 'x_rg57a_A']
SRC = {'filled': (FD, 'span_a40_%s.jsonl'), 'unfilled': (ND, 'span_a40_%s.jsonl'), 'width': (WD, 'span_d0_%s.jsonl')}

def ratios(path, near_only):
    M = span38.SpanMap(CELL=CELL, SHAPE=True); M.EDGES = (150.0, ZMAX)
    for l in open(path, encoding='utf-8'):
        e = json.loads(l); M.update([r for r in e['prof'] if r[0] <= ZMAX], e['odo'])
    for b in (0, 1):
        m = [M._med(b, q) for q in M.W[b] if M.C[q] >= M.N_MIN]
        if len(m) >= 10: M.nom[b] = float(np.percentile(m, M.PCT))
    qs = sorted(q for q in M.C if (M.Cn.get(q, 0) if near_only else M.C[q]) >= M.N_MIN)
    return {q: M.ratio(q) for q in qs}

def jump(R, J=0.15, STEP=5.0, T=0.12, BACK=15.0, LMAX=120.0):          # jump_rule.spans, fixed form
    q0, q1 = min(R), max(R); r = np.array([R.get(q, np.nan) for q in range(q0, q1 + 1)]); n = len(r); out = []
    st, bk = max(1, int(round(STEP / CELL))), max(1, int(round(BACK / CELL)))
    def run(r):
        res = []; i = 0
        while i < n - st:
            a = r[i]; b = np.nanmax(r[i + 1:i + 1 + st]) if np.isfinite(r[i + 1:i + 1 + st]).any() else np.nan
            if np.isfinite(a) and np.isfinite(b) and a <= 1 + T and b - a >= J:
                j = i + 1; calm = 0; e_ = None
                while j < n:
                    if np.isfinite(r[j]) and r[j] <= 1 + T: calm += 1
                    else: calm = 0
                    if calm >= bk: e_ = j - bk + 1; break
                    j += 1
                if e_ is not None and 10 <= (e_ - i) * CELL <= LMAX: res.append((i + 1, e_)); i = e_ + bk; continue
            i += 1
        return res
    for a, b in run(r): out.append([(q0 + a) * CELL, (q0 + b) * CELL])
    for a, b in run(r[::-1]): out.append([(q0 + n - b) * CELL, (q0 + n - a) * CELL])
    out.sort(); merged = []
    for s in out:
        if merged and s[0] <= merged[-1][1]: merged[-1][1] = max(merged[-1][1], s[1])
        else: merged.append(s)
    return [dict(start=a, end=b, loc=None) for a, b in merged]

def peak(R, LMAX, T=0.12, P=0.08, GAP=20.0, LMIN=10.0):              # peak_rule.switches
    q0, q1 = min(R), max(R); r = np.array([R.get(q, np.nan) for q in range(q0, q1 + 1)])
    s = np.array([np.nanmedian(r[max(0, i - 1):i + 2]) if np.isfinite(r[max(0, i - 1):i + 2]).any() else np.nan for i in range(len(r))])
    wide = np.where(np.isfinite(s) & (s >= 1 + T))[0]; regs = []
    for i in wide:
        if regs and (i - regs[-1][1]) * CELL <= GAP: regs[-1][1] = i
        else: regs.append([i, i])
    out = []
    for a, b in regs:
        if not LMIN <= (b - a + 1) * CELL <= LMAX: continue
        seg = s[a:b + 1]; pk = []
        for i in range(len(seg)):
            l = seg[max(0, i - 4):i]; rr = seg[i + 1:i + 5]
            if (not len(l) or seg[i] >= np.nanmax(l)) and (not len(rr) or seg[i] > np.nanmax(rr)):
                lo = min(np.nanmin(seg[:i + 1]), np.nanmin(seg[i:]))
                if seg[i] - max(lo, 1 + T) >= P or not pk: pk.append(i)
        if not pk: continue
        p1, p2 = pk[0], pk[-1]; loc = p1 + int(np.nanargmin(seg[p1:p2 + 1])) if p2 > p1 else p1
        f = lambda i: (q0 + a + i + 0.5) * CELL
        out.append(dict(start=f(p1), end=f(p2), loc=f(loc), lo=float(seg[loc])))
    return out

def score(S, R, pkn, tol):
    res = dict(found=0, n=0, es=[], ee=[], inside=0, false=[], km=(max(R) - min(R)) * CELL / 1000, sw=[]); used = []
    for sw in LAB.get(pkn, {}).get('switches', []):
        a, b = sw['s0'], sw['s1']; res['n'] += 1; m = [s for s in S if s['end'] > a - tol and s['start'] < b + tol]
        if not m: res['sw'].append((sw['name'], None)); continue
        st, en = min(x['start'] for x in m), max(x['end'] for x in m); used += m; res['found'] += 1
        res['es'].append(st - a); res['ee'].append(en - b)
        locs = [x['loc'] for x in m if x['loc'] is not None]; loc = locs[0] if locs else None
        res['inside'] += loc is not None and a <= loc <= b; res['sw'].append((sw['name'], [st, en, loc]))
    res['false'] = [s for s in S if s not in used]; return res

ALL = {}
for src, (d, pat) in SRC.items():
    for rule in ('jump', 'peak150', 'peak200'):
        for pkn in TUNE + VAL:
            R = ratios(os.path.join(d, pat % pkn), near_only=(rule == 'jump'))
            S = jump(R) if rule == 'jump' else peak(R, 150.0 if rule == 'peak150' else 200.0)
            ALL[(src, rule, pkn)] = (score(S, R, pkn, 10 if rule == 'jump' else 15), S, R)
def agg(src, rule, P):
    t = dict(found=0, n=0, es=[], ee=[], inside=0, nf=0, km=0.0)
    for p in P:
        r = ALL[(src, rule, p)][0]
        for k in ('found', 'n', 'inside'): t[k] += r[k]
        t['es'] += r['es']; t['ee'] += r['ee']; t['nf'] += len(r['false']); t['km'] += r['km']
    md = lambda x: f"{np.median(np.abs(x)):.0f}" if x else '-'
    loc = f"{t['inside']}/{t['n']}" if rule != 'jump' else '-'
    return f"{t['found']}/{t['n']} found, |start| {md(t['es'])} m, |end| {md(t['ee'])} m, loc inside {loc}, false {t['nf']} ({t['nf']/t['km']:.1f}/km)"
print(f"{'input':9s} {'rule':8s} | TUNING (ride, 13, 05a, 55) | VALIDATION (48, 54; 46, 57a)")
for rule in ('jump', 'peak150', 'peak200'):
    for src in SRC:
        print(f"{src:9s} {rule:8s} | {agg(src, rule, TUNE)} | {agg(src, rule, VAL)}")
print()
for src in ('filled',):
    for rule in ('jump', 'peak150', 'peak200'):
        print('==', src, rule)
        for p in TUNE + VAL:
            r = ALL[(src, rule, p)][0]
            for nm, v in r['sw']: print(f"  {p:10s} {nm[:30]:30s} " + ('MISSED' if v is None else f"{v[0]:.0f}-{v[1]:.0f} loc {v[2]}"))
            print(f"  {p:10s} false {len(r['false'])} in {r['km']:.2f} km: " + ' '.join(f"{x['start']:.0f}-{x['end']:.0f}" for x in r['false']))
json.dump({'|'.join(k): dict(spans=v[1], ratio={str(q): float(x) for q, x in v[2].items()},
           matched=[s for s in v[1] if s not in v[0]['false']]) for k, v in ALL.items()}, open(OUTP, 'w', encoding='utf-8'))
