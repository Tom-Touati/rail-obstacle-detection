"""Tables of eval/out/v28_plan.md.   python eval/v28_score.py step1 <own_eval dir> <csv dir> [switch.json]    |    suite <own_eval dir> <csv dir> <v28 tag> <v16 / v25 dir>"""
import glob, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blob_study_score import ride_metrics, suite_metrics   # noqa: E402
from suite_table import REAL, per_label                     # noqa: E402
import v27_score as S27                                     # noqa: E402
AJ = ['scen' + c for c in 'ABCDEFGHIJ']; load = lambda d, s, p: json.load(open(os.path.join(d, f'{s}__{p}', 'summary.json'), encoding='utf-8'))


def tot(d, s, pk):
    M = [(load(d, s, p), p) for p in pk]; m = [suite_metrics(*x) for x in M]; on = n = 0; pa = [0, 0]
    for x, p in M:
        for k, o in x['objects'].items():
            if not o.get('hazard') or (k in REAL and not p.startswith('ride')) or not per_label(o)['near']: continue
            c = o['conf>=0.3']['any_class']['coverage_by_band']; on += sum(v['matched'] for v in c.values())
            if o['class'] == 'person':
                for b in ('200-400', '400-700'): pa[0] += c[b]['matched']; pa[1] += c[b]['n_frames']
    pe = [x['person'] for x in m if x['person'] is not None]
    return dict(al=sum(x['alarmed'] for x in m), n=sum(x['n'] for x in m), fa=sum(x['fa'] for x in m), true=.2 * on, person=float(np.mean(pe)) if pe else 0., share=100 * pa[0] / max(1, pa[1]), wrong=sum(x['false_alarms']['conf>=0']['person_rows_not_on_person'] for x, _ in M))


ROW = lambda t, x: f"| {t} | {x['al']} / {x['n']} | {x['fa']:.1f} | {x['true']:.0f} | {x['share']:.0f} % | {x['person']:.0f} | {x['wrong']} |"
HEAD = '| version | hazards alarmed | false-alarm s | alarm s on true hazards | persons alarmed 200-700 m | mean first person m | wrong person rows |\n' + '|---' * 7 + '|'
if __name__ == '__main__':
    mode, d, c = sys.argv[1:4]
    if mode == 'step1':
        T = sorted({os.path.basename(x).split('__')[0] for x in glob.glob(d + '/*__scenA')}, key=lambda t: (t != 'v25', t != 'v25off', t[:2] == 'c_', t)); R = {t: tot(d, t, AJ) for t in T if all(os.path.exists(f'{d}/{t}__{p}/summary.json') for p in AJ + ['ride'])}
        print('Scenes A-J\n\n' + HEAD); [print(ROW(t, x)) for t, x in R.items()]
        print('\nRide (report only)\n\n| version | first steady alarm near / far m | first person near / far m | alarmed 400-700 m near / far / tripod % | tripod 200-400 % | switch 2 false-alarm frames | wrong person rows | switch-offs near / far |\n' + '|---' * 8 + '|')
        for t in R:
            r, x = ride_metrics(load(d, t, 'ride')), S27.ride_extra(os.path.join(c, f'{t}__ride.csv')); F = S27.frames_rows(os.path.join(c, f'{t}__ride.csv')); o = x['obj']; off = []
            for k in ('person_near', 'person_far'):
                a = [any(q['confidence'] >= .3 for q, n in m if n == k) for _, tr, m in F if 100 < tr[k] <= 700]; a = a[a.index(True):] if True in a else a; off.append(sum(u and not v for u, v in zip(a, a[1:])))
            cv = lambda k, b: 100 * (r[k]['cov'][b] or 0)
            print(f"| {t} | {o['person_near']['alarm']:.0f} / {o['person_far']['alarm']:.0f} | {o['person_near']['person']:.0f} / {o['person_far']['person']:.0f} | {cv('person_near', '400-700'):.0f} / {cv('person_far', '400-700'):.0f} / {cv('tripod', '400-700'):.0f} | {cv('tripod', '200-400'):.0f} | {r['fa_frames']} | {r['wrong_person']} | {off[0]} / {off[1]} |")
        if len(sys.argv) > 4:
            W = json.load(open(sys.argv[4], encoding='utf-8')); b = R['v25']; ok = {}
            for t, x in R.items():
                if t[:2] != 'c_': continue
                bad = [k for k, g in ((1, x['al'] >= b['al']), (2, x['true'] >= .95 * b['true']), (3, all(W[f'{t}|{q}|{m}']['inside'] >= W[f'v25|{q}|0']['inside'] - 1e-9 for q in ('SA', 'SF', 'SG', 'SI') for m in (0, 1)))) if not g]; ok[t] = bad; print(t, 'allowed' if not bad else f'breaks condition {bad}')
            L = [t for t, v in ok.items() if not v] or [t for t, v in ok.items() if len(v) == min(map(len, ok.values()))]; lo = min(R[t]['fa'] for t in L); w = max((t for t in L if R[t]['fa'] <= 1.05 * lo), key=lambda t: R[t]['true']); print('CHOSEN by the frozen rule:', w, '' if not ok[w] else '(no combination met all conditions)')
    else:
        tag, ref = sys.argv[4:6]; P = sorted(os.path.basename(x).split('__', 1)[1] for x in glob.glob(f'{d}/{tag}__*')); assert len(P) == 83, len(P); st = [p for p in P if '__' in p]
        for nm, pk in (('all 83', P), ('scenes A-J', AJ), (f'{len(st)} stress packages', st)):
            print(f'\n{nm}\n\n' + HEAD); [print(ROW(t, tot(q, t, pk))) for t, q in (('v16', ref), ('v25', ref), (tag, d))]
        print('\n| package | hazards v25 -> v28 of n | false-alarm s v16 / v25 / v28 | wrong person rows v25 -> v28 |\n|---|---|---|---|')
        for p in P:
            x, y, z = (tot(ref, 'v16', [p]), tot(ref, 'v25', [p]), tot(d, tag, [p])); print(f"| {p} | {y['al']} -> {z['al']} of {z['n']} | {x['fa']:.1f} / {y['fa']:.1f} / {z['fa']:.1f} | {y['wrong']} -> {z['wrong']} |")
