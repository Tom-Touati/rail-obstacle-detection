"""Frame-level DEV / CHECK detection for the turnout iterations (eval/out/turnout_iter_amendment.md sections 2-3).

    python eval/turnout_iter.py frames --sol solution_v23c --flags '{"ZONE_SIDE_FRAC": 0.8}' --tag c1 [--out eval/out/turnout_iter/frames_c1.json]

Sets come from eval/labels/turnout_iter_sets.json (+ turnout_iter_eye.json). Same detection as eval/turnout_study.py (static horizon, persistent
OwnTrack on the ride, single frames on RailGoerl24). Never reads evaluate.py."""
import argparse, csv, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import turnout_study as T


def metrics(rows):
    Tt = [r for r in rows if r['label'] == 'T']; Nn = [r for r in rows if r['label'] in ('P', 'S')]
    Pp = [r for r in rows if r['label'] == 'P']; Ss = [r for r in rows if r['label'] == 'S']
    f = lambda L: (sum(r['flag'] for r in L) / len(L)) if L else None
    return dict(nT=len(Tt), nP=len(Pp), nS=len(Ss), recall=f(Tt), fp=f(Nn), fpP=f(Pp), fpS=f(Ss))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('--sol', default='solution_v23c'); ap.add_argument('--flags', default='{}')
    ap.add_argument('--tag', required=True); ap.add_argument('--only'); ap.add_argument('--json', action='store_true'); ap.add_argument('--out')
    a = ap.parse_args()
    T.setup(a.sol); P, C = T.P, T.C
    for k, v in json.loads(a.flags).items():
        assert hasattr(P, k), k
        setattr(P, k, v)
    sets = json.load(open(os.path.join(T.PKG, 'eval/labels/turnout_iter_sets.json')))
    eye = {(e['scenario'], e['stem']): e for e in json.load(open(os.path.join(T.PKG, 'eval/labels/turnout_iter_eye.json')))['labels']}
    geo = json.load(open(os.path.join(T.PKG, 'eval/out/cue_refit_geometry.json'))); f = geo['f_px']
    RG = T.MAIN + '/eval/external/railgoerl24/seg/'
    items = {'DEV': {'ride': [], 'RG': []}, 'CHECK': {'ride': [], 'RG': []}}
    for g in items:
        items[g]['ride'] = sets['sets'][g]['ride']
        items[g]['RG'] = list(sets['sets'][g]['RG']) + [e for e in eye.values() if e['set'] == g and e['label'] in ('T', 'P', 'S')]
    out = {'tag': a.tag, 'flags': json.loads(a.flags)}
    # ride: all frames in order
    T.set_geom()
    fr = list(csv.DictReader(open(os.path.join(T.MAIN, 'frames.csv'))))
    tr = C.OwnTrack(); flag = {}
    for i, r_ in enumerate(fr):
        stem = f"{int(r_['index']):04d}_{r_['time_ms']}"
        lab = T.read_png(T.MAIN + '/tools/rails/seg_m2f/labels/' + stem + '.png'); rail = T.read_png(T.MAIN + '/tools/rails/seg_m2f/rail/' + stem + '.png')
        r, v = T.frame_result(lab, rail, tr, None)
        flag[i] = r['flag']
    out['ride_flags_total'] = int(sum(flag.values()))
    out['ride_flag_idx'] = [i for i, x in flag.items() if x]
    res = {}
    for g in [x for x in items if not a.only or x == a.only]:
        rows = [dict(set='ride', i=e['i'], label=e['label'], flag=flag[e['i']]) for e in items[g]['ride']]
        for e in items[g]['RG']:
            gg = geo['scenarios'][e['scenario']]
            T.set_geom(F_PX=f, F_TIMES_H=f * gg['h'], F_FOOT=f * (gg['h'] + 0.09), CAM_H=gg['h'], V_H=gg['v_h'], U_VP=gg['u_vp'])
            lab = T.read_png(RG + 'labels/' + e['stem'] + '.png'); rail = T.read_png(RG + 'rail/' + e['stem'] + '.png')
            r, v = T.frame_result(lab, rail, C.OwnTrack(), P.V_H)
            rows.append(dict(set='RG', scenario=e['scenario'], stem=e['stem'], label=e['label'], flag=r['flag']))
        res[g] = dict(rows=rows, pooled=metrics(rows), ride=metrics([r for r in rows if r['set'] == 'ride']), RG=metrics([r for r in rows if r['set'] == 'RG']))
    out['sets'] = res
    p = a.out or os.path.join(T.PKG, 'eval/out/turnout_iter', f'frames_{a.tag}.json')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(out, open(p, 'w'))
    if a.json:
        print(json.dumps({g: res[g]['pooled'] for g in res} | {'pooled': res[a.only]['pooled']}))
        return
    fmt = lambda x: '-' if x is None else f'{x:.2f}'
    for g in res:
        m = res[g]['pooled']
        print(f"{a.tag} {g}: T n={m['nT']} recall {fmt(m['recall'])} | P n={m['nP']} flag {fmt(m['fpP'])} | S n={m['nS']} flag {fmt(m['fpS'])} | P+S flag {fmt(m['fp'])}  (ride recall {fmt(res[g]['ride']['recall'])} fp {fmt(res[g]['ride']['fp'])}; RG recall {fmt(res[g]['RG']['recall'])} fp {fmt(res[g]['RG']['fp'])})")


if __name__ == '__main__':
    main()
