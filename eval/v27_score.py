"""v27 against v25 with the frozen limits of eval/out/v27_prereg.md, plus the report-only numbers. v16 is a reference column only.

    python eval/v27_score.py step1 --dir <eval/out/v27> --csv <runs/v27> [--ref16 <suite dir with v16__*>]
    python eval/v27_score.py final --cand v27 --dir ... --csv ... --ref16 ...
"""
import argparse, csv, glob, json, os, sys
import numpy as np
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blob_study_score import ride_metrics, suite_metrics  # noqa: E402
import own_eval as OE                                     # noqa: E402

STEP1 = ['scenA', 'scenC', 'scenE', 'scenG', 'scenA__rain', 'scenF__fog', 'scenG__night', 'scenI__motion']
OBJ = ('person_near', 'person_far', 'tripod'); ALL = OE.BAND_NAMES; EPS = 1e-9
PARTS = dict(v25v19='v19', v25v20='v20', v25v19v20='v19,v20', v25v20seg='v20seg', v25v20rule='v20rule', v25n6='n6')


def load(d, sol, pkg):
    f = os.path.join(d, f'{sol}__{pkg}', 'summary.json')
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else None


def meta(d, sol, pkg):
    f = os.path.join(d, f'{sol}__{pkg}.meta.json')
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else None


def frames_rows(res):
    """ride csv -> per frame (time, {name: true range}, [(row, matched name)]), own_eval's matching."""
    ins, *_ = OE.load_ins(); ti, odo = np.array(ins['t'], float), np.array(ins['odo'])
    lab = json.load(open(os.path.join(PKG, 'eval/labels/objects.json'), encoding='utf-8'))['objects']
    fr = [int(r['time_ms']) for r in csv.DictReader(open(os.path.join(PKG, 'frames.csv'), encoding='utf-8'))]; rows = OE.load_rows(res); out = []
    for t in fr:
        o = np.interp(t, ti, odo); tr = {x['name']: x['s_label_m'] - o for x in lab}; m = []
        for r in rows.get(t, []):
            b = min(((abs(r['range_m'] - z), n) for n, z in tr.items() if z > 0 and abs(r['range_m'] - z) <= OE.gate(z)), default=(0, None)); m.append((r, b[1]))
        out.append((t, tr, m))
    return out


def ride_extra(res):
    """first steady report, median |range error| of alarmed rows, false-alarm rate per band, longest tripod alarm gap, turnout 2 rows."""
    F = frames_rows(res); haz = {x['name'] for x in json.load(open(os.path.join(PKG, 'eval/labels/objects.json'), encoding='utf-8'))['objects'] if x['hazard']}; E = {}
    for n in OBJ:
        Z = [(tr[n], [r for r, k in m if k == n]) for _, tr, m in F if tr[n] > 0]
        def steady(f):
            ok = [any(f(r) for r in rs) for _, rs in Z]
            return next((Z[i][0] for i in range(len(ok) - 4) if ok[i] and sum(ok[i:i + 5]) >= 4), 0.0)
        e = {b: [] for b in ALL}
        for z, rs in Z:
            rs = [r for r in rs if r['confidence'] >= .3]
            if rs:
                e[ALL[next(i for i, (a, b) in enumerate(OE.BANDS) if a <= z < b)]].append(max(rs, key=lambda r: r['confidence'])['range_m'] - z)
        al = [any(r['confidence'] >= .3 for r in rs) for _, rs in Z]; first = next((i for i, a in enumerate(al) if a), len(al)); gap = g = 0
        for a in al[first:]:
            g = 0 if a else g + 1; gap = max(gap, g)
        E[n] = dict(report=steady(lambda r: True), alarm=steady(lambda r: r['confidence'] >= .3), person=steady(lambda r: r['confidence'] >= .3 and r['class'] == 'person'),
                    err={b: (float(np.median(np.abs(v))), float(np.median(v)), len(v)) if v else None for b, v in e.items()}, gap_s=gap * .2)
    fa = {b: 0 for b in ALL}
    for _, tr, m in F:
        for b in {ALL[next(i for i, (a, c) in enumerate(OE.BANDS) if a <= max(r['range_m'], 0) < c)] for r, k in m if r['confidence'] >= .3 and k not in haz}:
            fa[b] += 1
    return dict(obj=E, fa_band={b: n / len(F) for b, n in fa.items()}, t2=sum(any(k == 'turnout_2' for _, k in m) for *_, m in F) / len(F), rows=sum(len(m) for *_, m in F),
                fa_by={k: n for k in {x for *_, m in F for r, x in m if r['confidence'] >= .3 and x not in haz} for n in [sum(any(x == k and r['confidence'] >= .3 for r, x in m) for *_, m in F)]})


def suite(d, sol, pk):
    S = {p: load(d, sol, p) for p in pk}; miss = [p for p, v in S.items() if v is None]; M = {p: suite_metrics(v, p) for p, v in S.items() if v}
    mean = lambda k: float(np.mean([m[k] for m in M.values() if m[k] is not None])) if M else float('nan')
    return dict(n=len(M), miss=miss, haz=sum(m['n'] for m in M.values()), alarmed=sum(m['alarmed'] for m in M.values()), fa=sum(m['fa'] for m in M.values()), person=mean('person'), cov=mean('cov'),
                wrong=sum(S[p]['false_alarms']['conf>=0']['person_rows_not_on_person'] for p in M), per=M)


def judge(A, B, xa, xb, sa, sb):
    """base (A ride metrics, xa extra, sa suite) against candidate (B, xb, sb): list of (id, measure, base, cand, ok)."""
    C = []; add = lambda i, t, a, b, ok: C.append((i, t, a, b, bool(ok)))
    add('P1', 'ride false-alarm frames', A['fa_frames'], B['fa_frames'], B['fa_frames'] <= A['fa_frames']); add('P2', 'ride wrong person rows', A['wrong_person'], B['wrong_person'], B['wrong_person'] <= A['wrong_person'])
    for k in OBJ:
        add('P3', f'{k} first steady alarm m', A[k]['alarm'], B[k]['alarm'], B[k]['alarm'] >= A[k]['alarm'] - 5 - EPS)
    for k in OBJ[:2]:
        add('P4', f"{k} first steady 'person' m", A[k]['label'], B[k]['label'], B[k]['label'] >= A[k]['label'] - 5 - EPS)
    for k in OBJ:
        for b in ALL[:4]:
            a, c = A[k]['cov'][b], B[k]['cov'][b]
            if a is not None:
                add('P5', f'{k} alarmed share {b} m', a, c, c is not None and c >= a - (.05 if b == '400-700' else .02) - EPS)
        for b in ALL:
            a, c = xa['obj'][k]['err'][b], xb['obj'][k]['err'][b]
            if a and c:
                add('P6', f'{k} |range error| {b} m', round(a[0], 2), round(c[0], 2), c[0] <= a[0] + .1 + EPS)
    add('P7', f"hazards alarmed of {sa['haz']} ({sb['n']} packages)", sa['alarmed'], sb['alarmed'], sb['alarmed'] >= sa['alarmed'] and not sb['miss'] and not sa['miss']); add('P7', 'false-alarm time s', round(sa['fa'], 1), round(sb['fa'], 1), sb['fa'] <= sa['fa'] + 1 + EPS)
    add('P7', 'wrong person rows', sa['wrong'], sb['wrong'], sb['wrong'] <= sa['wrong']); add('P7', 'mean first person m', round(sa['person'], 1), round(sb['person'], 1), sb['person'] >= sa['person'] - 5 - EPS)
    add('P7', 'mean alarmed share 0-400 m', round(sa['cov'], 3), round(sb['cov'], 3), sb['cov'] >= sa['cov'] - .02 - EPS)
    return C


def table(cols, R, X, S):
    """plain comparison table, one column per version"""
    L = ['| measure | ' + ' | '.join(cols) + ' |', '|---|' + '---|' * len(cols)]; row = lambda t, f: L.append(f'| {t} | ' + ' | '.join(f(c) for c in cols) + ' |')
    n0 = lambda x: f'{x:.0f}' if x else 'never'
    for k, nm in zip(OBJ, ('near person', 'far person', 'tripod')):
        row(f'{nm}: first report m', lambda c: n0(X[c]['obj'][k]['report'])); row(f'{nm}: first steady alarm m', lambda c: n0(X[c]['obj'][k]['alarm']))
        if k != 'tripod':
            row(f"{nm}: first 'person' alarm m", lambda c: n0(X[c]['obj'][k]['person']))
            rad = dict(person_near=815, person_far=960)[k]
            row(f'{nm}: distance used (first radar echo {rad} m / by eye 800 m)', lambda c: f"{100 * X[c]['obj'][k]['alarm'] / rad:.0f} % / {100 * X[c]['obj'][k]['alarm'] / 800:.0f} %")
        row(f'{nm}: alarmed share ' + ' / '.join(ALL) + ' m', lambda c: ' / '.join('-' if R[c][k]['cov'][b] is None else f"{100 * R[c][k]['cov'][b]:.0f}" for b in ALL) + ' %')
        row(f'{nm}: median range error m, same bands', lambda c: ' / '.join(f"{X[c]['obj'][k]['err'][b][1]:+.1f}" if X[c]['obj'][k]['err'][b] else '-' for b in ALL))
    row('tripod: longest alarm gap s', lambda c: f"{X[c]['obj']['tripod']['gap_s']:.1f}")
    row('ride: false-alarm frames', lambda c: f"{R[c]['fa_frames']} ({', '.join(f'{a} {b}' for a, b in X[c]['fa_by'].items()) or '-'})"); row('ride: frames with a false alarm per band', lambda c: ' / '.join(f"{100 * X[c]['fa_band'][b]:.1f}" for b in ALL) + ' %')
    row('ride: wrong person rows', lambda c: str(R[c]['wrong_person'])); row('ride: rows; share of frames with a row on turnout 2', lambda c: f"{X[c]['rows']}; {100 * X[c]['t2']:.0f} %")
    for t, f in (('packages', lambda s: str(s['n'])), ('hazards alarmed', lambda s: f"{s['alarmed']} / {s['haz']}"), ('false-alarm time s', lambda s: f"{s['fa']:.1f}"), ('wrong person rows', lambda s: str(s['wrong'])), ("mean first 'person' m", lambda s: f"{s['person']:.0f}"), ('alarmed share 0-400 m', lambda s: f"{s['cov']:.3f}")):
        row('suite: ' + t, lambda c: f(S[c]))
    return L


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('mode', choices=['step1', 'final']); ap.add_argument('--dir', required=True); ap.add_argument('--csv', required=True); ap.add_argument('--ref16'); ap.add_argument('--csv16')
    ap.add_argument('--cand', nargs='+', default=['v25v19', 'v25v20', 'v25v19v20']); ap.add_argument('--pk', help='file with package paths (final)'); ap.add_argument('--own', help='file: names of packages run on own masks'); ap.add_argument('--out'); ap.add_argument('--causality', nargs='*', default=[], help='outputs of eval/v27_causality.py'); ap.add_argument('--parts', help='parts of --cand (final)'); a = ap.parse_args()
    cau = ''.join(open(f, encoding='utf-8').read() for f in a.causality)
    pk = STEP1 if a.mode == 'step1' else [os.path.basename(p) for p in open(a.pk).read().split() if os.path.basename(p) != 'ride']
    D = {c: a.dir for c in ['v25'] + a.cand}; V = {c: a.csv for c in D}
    if a.ref16:
        D['v16'] = a.ref16; V['v16'] = a.csv16
    cols = [c for c in ['v16', 'v25'] + a.cand if c in D and load(D[c], c, 'ride')]; R = {c: ride_metrics(load(D[c], c, 'ride')) for c in cols}; X = {c: ride_extra(os.path.join(V[c], f'{c}__ride.csv')) for c in cols}
    S = {c: suite(D[c], c, pk) for c in cols}; L = table(cols, R, X, S)
    for c in a.cand:
        if c in cols:
            C = judge(R['v25'], R[c], X['v25'], X[c], S['v25'], S[c]); own = [p for p in open(a.own).read().split() if p in pk] if a.own else None; parts = a.parts or PARTS.get(c, '?')
            M = {p: meta(V[c], c, p) for p in ['ride'] + pk}; want = {'own'} if ('v20' in parts.split(',') or 'v20seg' in parts.split(',')) else {'v16'}
            wrong = [p for p, m in M.items() if m is None or m['parts'] != parts or (m['masks'] not in want and not (own is not None and p not in own))]; codes = {m['code'] for m in M.values() if m}
            C.append(('S0', f'packages with the right parts, masks and one code version (of {len(M)})', len(M), len(M) - len(wrong), not wrong and len(codes) == 1 and len(pk) == (8 if a.mode == 'step1' else 82)))
            ok8 = f"parts {parts}: CAUSALITY CHECK PASSED" in cau; C.append(('P8', 'causality check', 'PASSED', 'PASSED' if ok8 else 'not shown', ok8))
            if own is not None:
                C += [('P7 own masks only', f'{t} ({len(own)} packages)', x, y, k) for i, t, x, y, k in judge(R['v25'], R[c], X['v25'], X[c], suite(D['v25'], 'v25', own), suite(D[c], c, own)) if i == 'P7']
            bad = [x for x in C if not x[4]]
            L += ['', f"**{c} against v25: {'PASS' if not bad else 'FAIL ' + ', '.join(sorted({x[0] for x in bad}))}**" + (f" (missing packages: {S[c]['miss']})" if S[c]['miss'] else '')] + [f'- {i} {t}: {x} -> {y}' for i, t, x, y, _ in bad]
            L += ['', '| package | alarmed | false-alarm s | mean person m | wrong person rows |', '|---|---|---|---|---|']
            for p in pk:
                x, y = S['v25']['per'].get(p), S[c]['per'].get(p)
                if x and y:
                    w = [load(D[s], s, p)['false_alarms']['conf>=0']['person_rows_not_on_person'] for s in ('v25', c)]
                    if a.mode == 'step1' or (x['alarmed'], round(x['fa'], 1)) != (y['alarmed'], round(y['fa'], 1)) or abs((x['person'] or 0) - (y['person'] or 0)) >= 1 or w[0] != w[1]:
                        L.append(f"| {p} | {x['alarmed']} -> {y['alarmed']} of {x['n']} | {x['fa']:.1f} -> {y['fa']:.1f} | {x['person'] or 0:.0f} -> {y['person'] or 0:.0f} | {w[0]} -> {w[1]} |")
    t = '\n'.join(L) + '\n'; print(t)
    if a.out:
        open(a.out, 'w', encoding='utf-8').write(t)


if __name__ == '__main__':
    main()
