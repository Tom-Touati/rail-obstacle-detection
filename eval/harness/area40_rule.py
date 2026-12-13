"""The user's jump rule (runs/night2/r_rails/jump_rule.py, same code and same grid) on the AREA RATIO of the connected component holding our track
(area40.py logs span_a40_<pkg>.jsonl) instead of the width of our followed band. Fixed form = jump_rule's chosen form (cell 2.5, J 0.15, STEP 5,
T 0.12, BACK 15); grid form = chosen on the tuning places only. END variants: 'nom' (back under 1+T, as jump_rule) and 'orig' (back under the value
just before the rise + T, or 1+T if lower). python area40_rule.py <folder with span_a40 logs> <labels json> <picture out> [folder with the span_d0 width logs]"""
import json, sys, os, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'variants')); import span38
D, LABP, PIC = sys.argv[1:4]; LAB = json.load(open(LABP, encoding='utf-8'))
def ratios(pkn, cell):
    M = span38.SpanMap(CELL=cell, SHAPE=True)
    for l in open(os.path.join(D, 'span_a40_%s.jsonl' % pkn), encoding='utf-8'):
        e = json.loads(l); M.update([r for r in e['prof'] if r[0] <= 400], e['odo'])
    for b in (0, 1):
        m = [M._med(b, q) for q in M.W[b] if M.C[q] >= M.N_MIN]
        if len(m) >= 10: M.nom[b] = float(np.percentile(m, M.PCT))
    qs = sorted(q for q in M.C if M.Cn.get(q, 0) >= M.N_MIN)
    return M, {q: M.ratio(q) for q in qs}
def spans(R, cell, J, STEP, T, BACK, end='nom', LMAX=120.0):
    if not R: return []
    q0, q1 = min(R), max(R); r = np.array([R.get(q, np.nan) for q in range(q0, q1 + 1)]); n = len(r); out = []
    st, bk = max(1, int(round(STEP / cell))), max(1, int(round(BACK / cell)))
    def run(r):
        res = []; i = 0
        while i < n - st:
            a = r[i]; b = np.nanmax(r[i + 1:i + 1 + st]) if np.isfinite(r[i + 1:i + 1 + st]).any() else np.nan
            if np.isfinite(a) and np.isfinite(b) and (end == 'orig' or a <= 1 + T) and b - a >= J:
                lvl = 1 + T if end == 'nom' else max(1.0, a) + T
                j = i + 1; calm = 0; e_ = None
                while j < n:
                    if np.isfinite(r[j]) and r[j] <= lvl: calm += 1
                    else: calm = 0
                    if calm >= bk: e_ = j - bk + 1; break
                    j += 1
                if e_ is not None and 10 <= (e_ - i) * cell <= LMAX: res.append((i + 1, e_)); i = e_ + bk; continue
            i += 1
        return res
    for a, b in run(r): out.append(((q0 + a) * cell, (q0 + b) * cell, 'fwd'))
    for a, b in run(r[::-1]): out.append(((q0 + n - b) * cell, (q0 + n - a) * cell, 'back'))
    out.sort(); merged = []
    for s in out:
        if merged and s[0] <= merged[-1][1]: merged[-1] = (merged[-1][0], max(merged[-1][1], s[1]), merged[-1][2] + '+' + s[2])
        else: merged.append(s)
    return merged
def score(form, pkns):
    tot = dict(hit=0, n=0, e10=0, false=0, km=0.0, es=[], ee=[]); lines = []
    for pkn in pkns:
        M, R = RR[(pkn, form['cell'])]; S = spans(R, **form); used = set()
        km = (max(R) - min(R)) * form['cell'] / 1000 if R else 0; tot['km'] += km
        for sw in LAB.get(pkn, {}).get('switches', []):
            a, b = sw['s0'], sw['s1']; tot['n'] += 1; m = [s for s in S if s[1] > a - 10 and s[0] < b + 10]
            if not m: lines.append(f"  {pkn:10s} {sw['name'][:34]:34s} MISSED"); continue
            s = (min(x[0] for x in m), max(x[1] for x in m)); used |= set(m); tot['hit'] += 1
            ea, eb = s[0] - a, s[1] - b; tot['e10'] += (abs(ea) <= 10) + (abs(eb) <= 10); tot['es'].append(ea); tot['ee'].append(eb)
            lines.append(f"  {pkn:10s} {sw['name'][:34]:34s} {s[0]:.0f}-{s[1]:.0f}  start {ea:+.0f}  end {eb:+.0f}")
        f = [s for s in S if s not in used]; tot['false'] += len(f)
        if f: lines.append(f"  {pkn:10s} false {len(f)}: " + ' '.join(f"{x[0]:.0f}-{x[1]:.0f}" for x in f))
    return tot, lines
def line(t):
    md = lambda x: f"{np.median(np.abs(x)):.0f}" if x else '-'
    return f"found {t['hit']}/{t['n']}, |start err| med {md(t['es'])} m, |end err| med {md(t['ee'])} m, ends within 10 m {t['e10']}/{2*t['n']}, false {t['false']} in {t['km']:.2f} km ({t['false']/max(t['km'],1e-9):.1f}/km)"
TUNE = ['ride', 'x_rg13_A', 'x_rg05a_A', 'x_rg55_A']; VAL = ['x_rg48_A', 'x_rg54_A', 'x_rg46_A', 'x_rg57a_A']
RR = {(p, c): ratios(p, c) for c in (2.5, 5.0) for p in TUNE + VAL}
FIXED = dict(cell=2.5, J=0.15, STEP=5.0, T=0.12, BACK=15.0)
best = {}
for end in ('nom', 'orig'):
    for cell in (2.5, 5.0):
        for J in (0.15, 0.25, 0.4):
            for STEP in (2.5, 5.0):
                for T in (0.08, 0.12):
                    for BACK in (5.0, 10.0, 15.0):
                        if STEP < cell: continue
                        form = dict(cell=cell, J=J, STEP=STEP, T=T, BACK=BACK, end=end); t, _ = score(form, TUNE)
                        key = (t['hit'] - 0.5 * t['false'], t['e10'])
                        if end not in best or key > best[end][0]: best[end] = (key, form)
for end in ('nom', 'orig'):
    for name, form in (('FIXED (jump_rule form)', dict(FIXED, end=end)), ('GRID (chosen on tuning only)', best[end][1])):
        print(f"\n=== end={end} {name}: {form}")
        for nm, P in (('TUNING', TUNE), ('VALIDATION', VAL)):
            t, L = score(form, P); print(f"{nm}: {line(t)}"); print('\n'.join(L))
# picture: ratio along the line around each labelled switch and on the crossing / parallel stretches, with the fixed-form spans (end=nom)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
PAN = [('ride', 760, 1180), ('x_rg13_A', 100, 450), ('x_rg48_A', 0, 200), ('x_rg54_A', 380, 700), ('x_rg55_A', None, None), ('x_rg05a_A', None, None), ('x_rg46_A', None, None), ('x_rg57a_A', None, None)]
fig, ax = plt.subplots(len(PAN), 1, figsize=(15, 2.3 * len(PAN)))
WID = os.path.join(sys.argv[4] if len(sys.argv) > 4 else D, 'span_d0_%s.jsonl')
for a, (p, x0, x1) in zip(ax, PAN):
    M, R = RR[(p, 2.5)]; q = sorted(R); x = np.array(q) * 2.5 + 1.25; y = np.array([R[k] for k in q])
    if x0 is None: x0, x1 = x.min(), x.max()
    sel = (x >= x0) & (x <= x1); a.plot(x[sel], y[sel], color='#1f5fbf', lw=1.2, label='component area ratio')
    if os.path.exists(WID % p):                                                            # the width ratio of the followed band (jump_rule's input), for comparison
        M2 = span38.SpanMap(CELL=2.5, SHAPE=True)
        for l in open(WID % p, encoding='utf-8'):
            e = json.loads(l); M2.update([r for r in e['prof'] if r[0] <= 400], e['odo'])
        for b in (0, 1):
            m = [M2._med(b, k) for k in M2.W[b] if M2.C[k] >= M2.N_MIN]
            if len(m) >= 10: M2.nom[b] = float(np.percentile(m, M2.PCT))
        q2 = sorted(k for k in M2.C if M2.Cn.get(k, 0) >= M2.N_MIN); x2 = np.array(q2) * 2.5 + 1.25; y2 = np.array([M2.ratio(k) for k in q2]); s2 = (x2 >= x0) & (x2 <= x1)
        a.plot(x2[s2], y2[s2], color='#999999', lw=0.9, label='band width ratio (before)')
    for sw in LAB.get(p, {}).get('switches', []): a.axvspan(sw['s0'], sw['s1'], color='#2ca02c', alpha=0.18)
    for s in spans(R, **dict(FIXED, end='nom')):
        if s[1] >= x0 and s[0] <= x1: a.axvspan(s[0], s[1], ymin=0.0, ymax=0.08, color='#d62728', alpha=0.8)
    a.axhline(1.12, color='k', lw=0.5, ls=':'); a.set_xlim(x0, x1); a.set_ylim(0.5, 3.0)
    a.set_title(f"{p} ({LAB.get(p, {}).get('role', '')[:40]})  green = labelled switch, red bar = detected span (fixed form)", fontsize=9, loc='left')
ax[0].legend(fontsize=8, loc='upper right'); ax[-1].set_xlabel('line position (odometer m)'); fig.tight_layout(); fig.savefig(PIC, dpi=90, pil_kwargs=dict(quality=88))
