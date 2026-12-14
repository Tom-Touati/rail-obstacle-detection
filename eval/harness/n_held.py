"""v41j held-out metrics (14 Dec): the frozen v41j (harness form v41jh, stored RailSem19 outputs) on the HELD eval30 packages only.
    python n_held.py EVAL30_JSON ROWS_DIR OUT_PREFIX [THR=0.48]
Rows are labelled exactly as m_auc_dump.ext_rows (same TOL / WIDE rules, same zmin). Three groups:
    humans      = rows on upright or lying persons
    non-humans  = rows on box / bicycle / ladder / wheelchair / branch / gate / any other labelled object
    switches    = rows on empty switch echoes (a negative kind, reported on its own)
Negatives for the AUC (as m_metrics.md): rows on empty switch echoes, ghost / competing echoes and nothing. Per group and range band: AUC (Mann-Whitney),
TPR at the FIXED threshold (share of positive rows >= THR), counts. Per thing: first alarm / lasting detection / lasting name (eval30.xscore at THR).
Switch echoes: seconds (pictures x 0.2 s) with a row on the echo >= 0.30 and >= THR; the switch words ('empty switch', 'object on switch') by what they
are on. False alarms: eval30's alarm seconds on nothing per minute at THR. Nothing is tuned here; never reads evaluate.py.
-> OUT_PREFIX.json (with every labelled row), OUT_PREFIX.png (needs matplotlib; python n_held.py --fig OUT_PREFIX draws it from the json)"""
import collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import eval30 as E
from common import TOL, package, load
from m_auc_dump import ext_rows
from m_auc import auc

BANDS = [('0-150', 0, 150), ('150-300', 150, 300), ('300-700', 300, 700), ('700+', 700, 1e9), ('all', 0, 1e9)]
GROUP = {'person': 'humans', 'lying person': 'humans', 'small object': 'non-humans', 'obstacle': 'non-humans'}
NEG = {'empty switch', 'ghost echo', 'nothing'}
WORDS = ('empty switch', 'object on switch')


def main():
    J = load(sys.argv[1]); rd = sys.argv[2]; pre = sys.argv[3]; thr = float(sys.argv[4]) if len(sys.argv) > 4 else 0.48
    names = [p for p in E.HELD if os.path.exists(os.path.join(rd, p + '.json'))]; X = []; R = {}
    for pn in names: R[pn] = load(os.path.join(rd, pn + '.json'))['rows']; X += ext_rows(pn, R[pn])
    out = dict(thr=thr, eval30_thr=J['external']['thr'], packages=names, missing=[p for p in E.HELD if p not in names], cells={}, things=[], switch=[], words={}, fa={})
    # per group x band
    for g in ('humans', 'non-humans'):
        for b, a0, a1 in BANDS:
            P = [x for x in X if GROUP.get(x[4]) == g and a0 <= x[5] < a1]; N = [x for x in X if x[4] in NEG and a0 <= x[5] < a1]
            out['cells'][f'{g}|{b}'] = dict(auc=auc([x[6] for x in P], [x[6] for x in N]) if P else None, tpr=float(np.mean([x[6] >= thr for x in P])) if P else None, n_pos=len(P), n_neg=len(N),
                                            tracks=len({(x[1], x[4]) for x in P}), recordings=len({x[1].split('~')[0] for x in P}), neg_kinds=dict(collections.Counter(x[4] for x in N)),
                                            neg_share_at_thr={k: round(float(np.mean([x[6] >= thr for x in N if x[4] == k])), 3) for k in NEG if any(x[4] == k for x in N)})
    for b, a0, a1 in BANDS:
        S = [x for x in X if x[4] == 'empty switch' and a0 <= x[5] < a1]
        out['cells'][f'switches|{b}'] = dict(n_rows=len(S), tracks=len({x[1] for x in S}), share_ge_030=float(np.mean([x[6] >= 0.30 for x in S])) if S else None, share_ge_thr=float(np.mean([x[6] >= thr for x in S])) if S else None,
                                             median_conf=float(np.median([x[6] for x in S])) if S else None)
    # things (eval30 at its threshold, which must equal thr)
    for t in J['external']['things']:
        if t['package'] in names: out['things'].append({k: t.get(k) for k in ('package', 'name', 'cls', 'kind', 'from_m', 'to_m', 'first_alarm_m', 'detected_m', 'classified_m', 'first_named_m', 'names_at_alarm', 'wrong_names', 'alarm_share')})
    # switch echoes: time above 0.30 / thr, range span
    for pn in names:
        pk = package(pn)
        for e in pk.get('echoes', []):
            if e['kind'] != 'switch': continue
            n = 0; a30 = []; at = []; cls = collections.Counter()
            for i in range(min(len(pk['frames']), len(R[pn]))):
                z = e['z'].get(str(i))
                if z is None: continue
                n += 1; on = [r for r in R[pn][i] if abs(r['range_m'] - z) <= TOL(z)]
                if not on: continue
                m = max(on, key=lambda r: r['confidence']); cls[m['class']] += 1
                if m['confidence'] >= 0.30: a30.append(z)
                if m['confidence'] >= thr: at.append(z)
            out['switch'].append(dict(package=pn, pictures=n, s_ge_030=round(0.2 * len(a30), 1), s_ge_thr=round(0.2 * len(at), 1), span_ge_030=[round(max(a30)), round(min(a30))] if a30 else None,
                                      span_ge_thr=[round(max(at)), round(min(at))] if at else None, classes=dict(cls.most_common())))
    # switch words by what they are on
    W = collections.Counter((x[7], x[4]) for x in X if x[7] in WORDS)
    out['words'] = {f'{w} on {k}': n for (w, k), n in W.most_common()}
    right = sum(n for (w, k), n in W.items() if (w == 'empty switch' and k == 'empty switch') or (w == 'object on switch' and GROUP.get(k)))
    out['words_right'] = [right, sum(W.values())]
    # false alarms on nothing (eval30, all zones) per package
    for p in J['external']['packages']:
        if p['package'] in names:
            m = sum(p['minutes'].values()); s = sum(p['fa_s'].values()); out['fa'][p['package']] = dict(minutes=round(m, 2), fa_s=s, s_per_min=round(s / m, 2) if m else None, events=sum(p['fa_events'].values()), wrong_person_events=sum(p['wrong_person_events'].values()))
    out['rows'] = X
    json.dump(out, open(pre + '.json', 'w', encoding='utf-8'), indent=1)
    try: figure(X, out, pre + '.png', thr)
    except ImportError: print('no matplotlib here: python n_held.py --fig OUT_PREFIX elsewhere')
    print(json.dumps(out['cells'], indent=0)[:3000])


def figure(X, out, path, thr):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(18, 5.2))
    col = {'humans': '#257de0', 'non-humans': '#00b894', 'empty switch': '#f47230', 'ghost echo': '#9b59b6', 'nothing': '#7f8c8d'}
    a = ax[0]
    for k in ('nothing', 'ghost echo', 'empty switch'):
        Y = [x for x in X if x[4] == k]; a.scatter([x[5] for x in Y], [x[6] for x in Y], s=4, c=col[k], alpha=0.35, label=f'{k} ({len(Y)} rows)')
    Y = [x for x in X if GROUP.get(x[4]) == 'humans']; a.scatter([x[5] for x in Y], [x[6] for x in Y], s=4, c=col['humans'], alpha=0.5, label=f'humans ({len(Y)} rows)')
    a.axhline(thr, color='k', ls='--', lw=1); a.text(5, thr + 0.01, f'fixed threshold {thr}', fontsize=8)
    a.set_xlabel('row range (m)'); a.set_ylabel('row confidence'); a.set_title('HELD: every row, by what it is on'); a.legend(fontsize=7, markerscale=3, loc='lower right')
    a = ax[1]; pk = sorted({x[1] for x in X if GROUP.get(x[4]) == 'humans'})
    for j, pn in enumerate(pk):
        Y = sorted([x for x in X if x[1] == pn and GROUP.get(x[4]) == 'humans'], key=lambda x: x[2]); a.plot([x[5] for x in Y], [x[6] for x in Y], '.', ms=2.5, label=pn.replace('x_', ''), color=plt.cm.tab10(j % 10))
    a.axhline(thr, color='k', ls='--', lw=1); a.set_xlabel('range (m)'); a.set_ylabel('confidence'); a.set_title('HELD humans: confidence vs range per package'); a.legend(fontsize=7, markerscale=4); a.invert_xaxis()
    a = ax[2]; b = [b for b, _, _ in BANDS if b != 'all']; c = out['cells']
    h = [c[f'humans|{x}']['tpr'] or 0 for x in b]; s = [c[f'switches|{x}']['share_ge_thr'] or 0 for x in b]
    xs = np.arange(len(b)); a.bar(xs - 0.2, h, 0.4, color=col['humans'], label='humans: TPR at thr (rows)'); a.bar(xs + 0.2, s, 0.4, color=col['empty switch'], label='empty switch rows >= thr')
    for i, x in enumerate(b):
        a.text(i - 0.2, h[i] + 0.02, f"AUC {c[f'humans|{x}']['auc']:.2f}\n{c[f'humans|{x}']['tracks']} tr" if c[f'humans|{x}']['auc'] is not None else f"{c[f'humans|{x}']['tracks']} tr", ha='center', fontsize=7)
        a.text(i + 0.2, s[i] + 0.02, f"{c[f'switches|{x}']['n_rows']} rows", ha='center', fontsize=7)
    a.set_xticks(xs); a.set_xticklabels([x + ' m' for x in b]); a.set_ylim(0, 1.15); a.set_title('HELD by range band (no non-human objects in HELD)'); a.legend(fontsize=7, loc='upper right')
    fig.tight_layout(); fig.savefig(path, dpi=110)


if __name__ == '__main__':
    if sys.argv[1] == '--fig':
        o = json.load(open(sys.argv[2] + '.json', encoding='utf-8')); figure(o['rows'], o, sys.argv[2] + '.png', o['thr'])
    else: main()
