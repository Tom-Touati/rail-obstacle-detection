"""o_multi (14 Dec): the frozen v41j on a multi-object test. Route 2 of the brief: no fresh labelled non-human / switch data was on disk, so
LEAVE-ONE-RECORDING-OUT on the DEV object recordings: per recording, the k-NN store (store18_v3.npz) and the strip evidence fit (llr18_v3.json)
were rebuilt WITHOUT it (night_d dino18.py store / llr, regions r18c, same settings; the rebuild with every recording equals the shipped files
bit for bit) and v41jh (the m_metrics replay of v41j) was played on that recording's packages only, nothing else changed. Plus the HELD rows
(n_held run, shipped artefacts, no HELD recording in any artefact) for humans, empty track and the rg43 switch echo.
    python o_multi.py OUT_PREFIX [THR=0.48]           (server; paths below)        python o_multi.py --fig OUT_PREFIX   (draws from the json)
Rows are labelled exactly as m_auc_dump.ext_rows (same TOL / WIDE rules). Groups: humans (upright + lying persons), non-humans (box, bicycle,
ladder, wheelchair, branch, gate), switches (rows on empty switch echoes = hard negatives; objects at a switch = labelled things with a switch
echo within 30 m, or the picture in a by-eye switch zone). Negatives for every AUC: rows on empty switch echoes, ghost echoes and nothing. Nothing is tuned here; never reads evaluate.py."""
import collections, glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np

BANDS = [('0-150', 0, 150), ('150-300', 150, 300), ('300-700', 300, 700), ('700+', 700, 1e9), ('all', 0, 1e9)]
GROUP = {'person': 'humans', 'lying person': 'humans', 'small object': 'non-humans', 'obstacle': 'non-humans'}
NEG = {'empty switch', 'ghost echo', 'nothing'}
WORDS = ('empty switch', 'object on switch')
H = os.path.expanduser('~')
FOLDS = {'rg11': ['x_rg11_A', 'x_rg11_A~n'], 'rg12': ['x_rg12_A', 'x_rg12_A~n'], 'rg13': ['x_rg13_A', 'x_rg13_A~n'], 'rg14': ['x_rg14_A', 'x_rg14_A~n'],
         'rg57a': ['x_rg57a_A', 'x_rg57a_A~n'], 'rg46': ['x_rg46_A', 'x_rg46_A~n'], 'rg48': ['x_rg48_A', 'x_rg48_A~n'], 'rg54': ['x_rg54_A', 'x_rg54_A~n'], 'rg55': ['x_rg55_A']}
HELD_ROWS = f'{H}/night_held/x11/e30/rows/v41jh-5972107f2707-6cc4e22f-66e5d4-9dc2f4'; HELD_J = [f'{H}/night_held/e30_part{s}/eval30.json' for s in ('', '2', '3')]
INS_ROWS = f'{H}/night_metrics/x11/e30/rows/v41jh-a2a05fc9da92-6cc4e22f-66e5d4-9dc2f4'; INS_J = f'{H}/night_metrics/e30_full/eval30.json'


def sources():
    """[(set, package, rows dir, eval30 json)]: 'loro' = fold runs, 'held' = n_held run, 'insample' = the same fold packages with the shipped artefacts"""
    S = []
    for rec, pks in FOLDS.items():
        d = glob.glob(f'{H}/night_multi/x11_{rec}/e30/rows/v41jh-*'); j = f'{H}/night_multi/e30_{rec}/eval30.json'
        for pn in pks:
            if d and os.path.exists(os.path.join(d[0], pn + '.json')) and os.path.exists(j): S.append(('loro', pn, d[0], j))
            S.append(('insample', pn, INS_ROWS, INS_J))
    import eval30 as E
    for pn in E.HELD:
        j = next((x for x in HELD_J if os.path.exists(x) and any(p['package'] == pn for p in json.load(open(x))['external']['packages'])), None)
        if j: S.append(('held', pn, HELD_ROWS, j))
    return S


def at_switch(pk, i, z):
    if 'switch' in str(pk['frames'][i].get('zone', '')): return True          # the source picture lies in a by-eye switch zone (switch_labels.json)
    return any(e['kind'] == 'switch' and e['z'].get(str(i)) is not None and abs(e['z'][str(i)] - z) <= 30.0 for e in pk.get('echoes', []))


def main():
    from common import TOL, package, load
    from m_auc_dump import ext_rows
    pre = sys.argv[1]; thr = float(sys.argv[2]) if len(sys.argv) > 2 else 0.48; out = dict(thr=thr, sets={}, cells={}, things=[], switch=[], words={}, fa={}, rows={})
    for st, pn, rd, jp in sources():
        R = load(os.path.join(rd, pn + '.json'))['rows']; pk = package(pn); X = ext_rows(pn, R)
        for x in X: x.append(bool(GROUP.get(x[4]) == 'non-humans' and at_switch(pk, x[2], x[5])))      # x[9]: a real object near a switch echo
        out['rows'].setdefault(st, []).extend(X); out['sets'].setdefault(st, []).append(pn); J = load(jp)
        for t in J['external']['things']:
            if t['package'] == pn: out['things'].append(dict(set=st, **{k: t.get(k) for k in ('package', 'name', 'cls', 'kind', 'from_m', 'to_m', 'first_alarm_m', 'detected_m', 'classified_m', 'names_at_alarm')}))
        for p in J['external']['packages']:
            if p['package'] == pn:
                m = sum(p['minutes'].values()); s = sum(p['fa_s'].values()); out['fa'][f'{st}|{pn}'] = dict(minutes=round(m, 2), fa_s=s, events=sum(p['fa_events'].values()), wrong_person_events=sum(p['wrong_person_events'].values()), radar=not pn.endswith('~n'), thr=J['external']['thr'])
        for e in pk.get('echoes', []):                                                     # switch echoes: time above 0.30 / thr
            if e['kind'] != 'switch': continue
            n = 0; a30 = []; at = []; cls = collections.Counter()
            for i in range(min(len(pk['frames']), len(R))):
                z = e['z'].get(str(i))
                if z is None or z < 28: continue
                n += 1; on = [r for r in R[i] if abs(r['range_m'] - z) <= TOL(z)]
                if not on: continue
                m_ = max(on, key=lambda r: r['confidence']); cls[m_['class']] += 1
                if m_['confidence'] >= 0.30: a30.append(z)
                if m_['confidence'] >= thr: at.append(z)
            out['switch'].append(dict(set=st, package=pn, echo=e['name'], pictures=n, s_ge_030=round(0.2 * len(a30), 1), s_ge_thr=round(0.2 * len(at), 1), span_ge_030=[round(max(a30)), round(min(a30))] if a30 else None, classes=dict(cls.most_common())))
    from m_auc import auc
    out['rows']['loro+held'] = out['rows'].get('loro', []) + out['rows'].get('held', [])            # the held-out test = LORO rows + HELD rows
    for st, X in list(out['rows'].items()):
        T = X
        for g in ('humans', 'non-humans'):
            for b, a0, a1 in BANDS:
                P = [x for x in T if GROUP.get(x[4]) == g and a0 <= x[5] < a1]; N = [x for x in T if x[4] in NEG and a0 <= x[5] < a1]
                out['cells'][f'{st}|{g}|{b}'] = dict(auc=auc([x[6] for x in P], [x[6] for x in N]) if P and N else None, tpr=float(np.mean([x[6] >= thr for x in P])) if P else None, n_pos=len(P), n_neg=len(N),
                                                     tracks=len({(x[1], x[4]) for x in P}), recordings=len({x[1].split('~')[0] for x in P}), neg_kinds=dict(collections.Counter(x[4] for x in N)))
        for b, a0, a1 in BANDS:
            S = [x for x in T if x[4] == 'empty switch' and a0 <= x[5] < a1]; P = [x for x in T if x[9] and a0 <= x[5] < a1]
            out['cells'][f'{st}|switches|{b}'] = dict(n_rows=len(S), tracks=len({x[1] for x in S}), share_ge_030=float(np.mean([x[6] >= 0.30 for x in S])) if S else None, share_ge_thr=float(np.mean([x[6] >= thr for x in S])) if S else None,
                                                      obj_rows=len(P), obj_tracks=len({x[1] for x in P}), auc_obj_vs_empty=auc([x[6] for x in P], [x[6] for x in S]) if P and S else None, obj_tpr=float(np.mean([x[6] >= thr for x in P])) if P else None)
        W = collections.Counter((x[7], 'object at switch' if x[9] else x[4]) for x in T if x[7] in WORDS); out['words'][st] = {f'{w} on {k}': n for (w, k), n in W.most_common()}
        out['words'][st + '_right'] = [sum(n for (w, k), n in W.items() if (w == 'empty switch' and k == 'empty switch') or (w == 'object on switch' and k in ('object at switch', 'person', 'lying person', 'small object', 'obstacle'))), sum(W.values())]
    json.dump(out, open(pre + '.json', 'w', encoding='utf-8'), indent=1)
    print(json.dumps({k: v for k, v in out['cells'].items()}, indent=0)[:6000])


def figure(o, path):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    thr = o['thr']; X = o['rows']['loro+held']; fig, ax = plt.subplots(1, 4, figsize=(24, 5.6))
    col = {'humans': '#257de0', 'non-humans': '#00b894', 'empty switch': '#f47230', 'ghost echo': '#9b59b6', 'nothing': '#7f8c8d', 'objsw': '#c0392b'}
    for a, g in ((ax[0], 'humans'), (ax[1], 'non-humans')):
        for k in ('nothing', 'ghost echo', 'empty switch'):
            Y = [x for x in X if x[4] == k]; a.scatter([x[5] for x in Y], [x[6] for x in Y], s=3, c=col[k], alpha=0.25, label=f'{k} ({len(Y)} rows)')
        Y = [x for x in X if GROUP.get(x[4]) == g]; a.scatter([x[5] for x in Y], [x[6] for x in Y], s=5, c=col[g], alpha=0.6, label=f'{g} ({len(Y)} rows, {len({(x[1], x[4]) for x in Y})} tracks)')
        a.axhline(thr, color='k', ls='--', lw=1); a.text(700, thr + 0.01, f'fixed threshold {thr}', fontsize=8); a.set_xscale('symlog', linthresh=100); a.set_xlim(20, 1000)
        a.set_xlabel('row range (m, log beyond 100)'); a.set_ylabel('row confidence'); a.set_title(f'held-out ({"LORO lying + HELD" if g == "humans" else "LORO"}): {g} vs negatives'); a.legend(fontsize=7, markerscale=3, loc='lower right')
    a = ax[2]; S = [x for x in X if x[4] == 'empty switch']; P = [x for x in X if x[9]]
    a.scatter([x[5] for x in S], [x[6] for x in S], s=5, c=col['empty switch'], alpha=0.5, label=f'empty switch echo ({len(S)} rows, {len({x[1] for x in S})} pk)')
    a.scatter([x[5] for x in P], [x[6] for x in P], s=5, c=col['objsw'], alpha=0.6, label=f'real object at a switch ({len(P)} rows, {len({x[1] for x in P})} pk)')
    a.axhline(thr, color='k', ls='--', lw=1); a.axhline(0.30, color='grey', ls=':', lw=1); a.set_xlabel('row range (m)'); a.set_ylabel('row confidence'); a.set_title('switches (LORO + HELD): empty vs object'); a.legend(fontsize=7, markerscale=3, loc='lower right'); a.set_xlim(0, 700)
    a = ax[3]; b = [b for b, _, _ in BANDS if b != 'all']; c = o['cells']; xs = np.arange(len(b)); w = 0.27
    for k, (key, lab, cc) in enumerate((('humans', 'humans TPR', col['humans']), ('non-humans', 'non-humans TPR', col['non-humans']))):
        v = [c[f'loro+held|{key}|{x}']['tpr'] or 0 for x in b]; a.bar(xs + (k - 1) * w, v, w, color=cc, label=lab + ' at thr')
        for i, x in enumerate(b):
            q = c[f'loro+held|{key}|{x}']; a.text(i + (k - 1) * w, v[i] + 0.02, (f"AUC {q['auc']:.2f}\n" if q['auc'] is not None else '') + f"{q['tracks']} tr/{q['recordings']} rec", ha='center', fontsize=6)
    v = [c[f'loro+held|switches|{x}']['share_ge_thr'] or 0 for x in b]; a.bar(xs + w, v, w, color=col['empty switch'], label='empty switch rows >= thr')
    for i, x in enumerate(b): a.text(i + w, v[i] + 0.02, f"{c[f'loro+held|switches|{x}']['n_rows']} rows\n{c[f'loro+held|switches|{x}']['tracks']} pk", ha='center', fontsize=6)
    a.set_xticks(xs); a.set_xticklabels([x + ' m' for x in b]); a.set_ylim(0, 1.25); a.set_title('held-out group x band (TPR at 0.48; AUC vs all negatives)'); a.legend(fontsize=7, loc='upper right')
    fig.tight_layout(); fig.savefig(path, dpi=105)


if __name__ == '__main__':
    if sys.argv[1] == '--fig': figure(json.load(open(sys.argv[2] + '.json', encoding='utf-8')), sys.argv[2] + '.png')
    else: main()
