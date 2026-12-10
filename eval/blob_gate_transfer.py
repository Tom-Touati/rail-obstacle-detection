"""T1-T3 of the blob study (prereg section 6): the single-frame gate (no moving statistic, spatial neighbours only) of
solution_v22/railprofile.py applied with the same code to H0 queries of the ride, RailGoerl24 and OSDaR23, and to the H1 persons
of RailGoerl24 (and, report only, to the two labelled ride persons).

    python eval/blob_gate_transfer.py collect <ride|rg|osdar>
    python eval/blob_gate_transfer.py table      -> eval/out/blob_study_transfer.md
"""
import argparse, csv, gzip, json, math, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import blob_study as B  # noqa: E402
import blob_study_tables as T  # noqa: E402
sys.path.insert(0, os.path.join(B.PKG, 'solution_v22'))
import railprofile as RP  # noqa: E402
from camera import FrameView  # noqa: E402
import params as P  # noqa: E402
FX = B.FX
OUT = B.OUT
TAU = float(os.environ.get('BLOB_TAU', '0'))     # 0 = single-frame gate (T1-T3); 3 = the run-time moving statistic (diagnostic)
SUF = '' if TAU <= 0 else f'_ema{TAU:g}'


def gated_queries(ds, key, view, others, skip, prof):
    rng = B.rng_for(ds, key)
    out = []
    for _ in range(B.Q_PER):
        hp = math.exp(rng.uniform(math.log(B.HP_LO), math.log(B.HP_HI)))
        Z = P.F_PX * P.PERSON_H_M / hp
        if skip(Z):
            continue
        c, mine = B.cues_and_blobs(view, Z, others)
        if c is None:
            continue
        g = prof.flags(c['hp'])
        raw = int(c['thing'] > 0); rawp = int(c['person'] > 0)
        called = int(raw and ((rawp and g[1]) or g[0]))
        calledp = int(rawp and g[1])
        out.append([round(hp, 2), B.tier_of_hp(c['hp']), raw, called, rawp, calledp])
    return out


def collect(ds):
    res = {}
    if ds == 'ride':
        from tracking import Ego
        from PIL import Image
        ego = Ego()
        for r in csv.DictReader(open(os.path.join(B.PKG, 'ins.csv'))):
            s = {k: (float(v) if k not in ('time_ms', 'fix_quality') else v) for k, v in r.items()}
            s['time_ms'] = int(s['time_ms']); ego.add(s)
        objs = json.load(open(os.path.join(B.PKG, 'eval', 'labels', 'objects.json')))['objects']
        haz = [o['s_label_m'] for o in objs if o['hazard']]; allo = [o['s_label_m'] for o in objs]
        persons = [o for o in objs if o['class'] == 'person']
        h1 = []
        prof_ride = RP.RailProfile(tau_s=TAU)
        for r in csv.DictReader(open(os.path.join(B.PKG, 'frames.csv'))):
            i, t = int(r['index']), int(r['time_ms'])
            stem = os.path.splitext(os.path.basename(r['file']))[0]
            lab = np.array(Image.open(os.path.join(B.PKG, 'tools/rails/seg_m2f/labels', stem + '.png')))
            rail = np.array(Image.open(os.path.join(B.PKG, 'tools/rails/seg_m2f/rail', stem + '.png')))
            t_exp = t - P.FRAME_LATENCY_MS
            odo = ego.odo_at(t_exp); pitch = ego.pitch_at(t_exp)
            view = FrameView(lab, rail, P.V_H + P.PITCH_ROW_A + P.PITCH_ROW_B * pitch if pitch is not None else P.V_H)
            prof = prof_ride; prof.update(view, t)
            res[i] = gated_queries('ride', i, view, [s - odo for s in allo], lambda Z: any(abs(Z + odo - s) < 30 for s in haz), prof)
            for o in persons:
                Z = o['s_label_m'] - odo
                if 25 < Z < 1000:
                    c, _ = B.cues_and_blobs(view, Z, [q['s_label_m'] - odo for q in objs if q is not o])
                    if c is not None:
                        g = prof.flags(c['hp'])
                        h1.append([i, o['name'], round(c['hp'], 1), B.tier_of_hp(c['hp']), int(c['thing'] > 0), int(c['thing'] > 0 and ((c['person'] > 0 and g[1]) or g[0])),
                                   int(c['person'] > 0), int(c['person'] > 0 and g[1])])
        json.dump(dict(h0=res, h1=h1), gzip.open(os.path.join(OUT, f'gate_ride{SUF}.json.gz'), 'wt', encoding='utf-8'))
    elif ds == 'rg':
        geo = json.load(open(os.path.join(B.PKG, 'eval', 'out', 'cue_refit_geometry.json'), encoding='utf-8'))
        sc = {s: g for s, g in geo['scenarios'].items() if g['clean']}
        rg = FX.default_root('eval', 'external', 'railgoerl24')
        truth = [t for t in json.load(open(os.path.join(rg, 'truth.json'), encoding='utf-8')) if t['scenario'] in sc]
        h1 = []
        for n, t in enumerate(sorted(truth, key=lambda t: t['stem'])):
            lab, rail = FX.read_seg(os.path.join(rg, 'seg'), t['stem'])
            if lab is None:
                continue
            FX.set_geom(**FX.rg_geom(sc[t['scenario']], geo['f_px']))
            view = FrameView(lab, rail, v_h=P.V_H)
            prof = RP.RailProfile(tau_s=0); prof.update(view, 0)
            objs = FX.rg_objects(view, t['boxes'], 1.0, 1.0)
            near = [o for o in objs if o['lat'] is None or abs(o['lat']) <= 2.5]
            res[n] = gated_queries('rg', t['stem'], view, [o['Z'] for o in near if o['lat'] is not None],
                                   lambda Z: any(abs(math.log(o['Z'] / Z)) < 0.25 for o in near), prof)
            for o in objs:                                   # H1 as in rg_frame
                if o['cls'] != 'person' or o['trunc'] or o['lat'] is None or abs(o['lat']) > 1.0:
                    continue
                c, _ = B.cues_and_blobs(view, o['Z'], [q['Z'] for q in near if q is not o and q['lat'] is not None and q['cls'] == 'person'])
                if c is not None:
                    g = prof.flags(c['hp'])
                    h1.append([n, t['scenario'], round(c['hp'], 1), B.tier_of_hp(c['hp']), int(c['thing'] > 0),
                               int(c['thing'] > 0 and ((c['person'] > 0 and g[1]) or g[0])), int(c['person'] > 0), int(c['person'] > 0 and g[1])])
            if n % 500 == 0:
                print('rg', n, flush=True)
        FX.set_geom()
        json.dump(dict(h0=res, h1=h1), gzip.open(os.path.join(OUT, 'gate_rg.json.gz'), 'wt', encoding='utf-8'))
    else:
        root = FX.default_root('eval', 'external', 'osdar23')
        for seq in sorted(os.listdir(root)):
            d = os.path.join(root, seq)
            if not os.path.isfile(os.path.join(d, 'truth.json')):
                continue
            truth = json.load(open(os.path.join(d, 'truth.json'), encoding='utf-8'))
            FX.osdar_setup(truth)
            prof = RP.RailProfile(tau_s=TAU)
            for n, fr in enumerate(truth['frames']):
                lab, rail = FX.read_seg(os.path.join(d, 'seg'), fr['frame'][:-4])
                if lab is None:
                    continue
                view = FrameView(lab, rail)
                prof.update(view, 100 * n)
                haz = FX.osdar_haz(fr)
                res[f'{seq}:{n}'] = gated_queries('os', f'{seq}:{n}', view, [o['X'] - 0.07 for o in haz],
                                                  lambda Z: any(abs(math.log(max(o['X'] - 0.07, 1.0) / Z)) < 0.25 for o in haz), prof)
        FX.set_geom()
        json.dump(dict(h0=res, h1=[]), gzip.open(os.path.join(OUT, f'gate_osdar{SUF}.json.gz'), 'wt', encoding='utf-8'))
    print(ds, 'done')


def table():
    types = T.load(OUT)
    L = ['# Blob study: transfer criteria T1-T3 (single-frame gate, prereg section 6)', '',
         'Generated by `eval/blob_gate_transfer.py table`. Call rate = share of H0 queries with a blob that the gate calls '
         '(`railprofile.RailProfile(tau_s=0)`: spatial neighbours only, constants of prereg section 4). Judged tiers = hp >= 16 px. '
         'Raw = the v16 blob rate of the same queries.', '']
    stats = {}
    keymap = {'ride': lambda r: r['i'], 'rg': lambda r: r['i'], 'osdar': lambda r: None}
    for ds in ('ride', 'rg', 'osdar'):
        p = os.path.join(OUT, f'gate_{ds}{SUF}.json.gz')
        if not os.path.exists(p):
            continue
        G = json.load(gzip.open(p, 'rt', encoding='utf-8'))
        recs = types[ds]
        # join on frame order
        if ds == 'osdar':
            keys = list(G['h0'].keys())
        rows = []
        for idx, r in enumerate(recs):
            k = str(r['i']) if ds != 'osdar' else f"{r['grp']}:{r['i']}"
            q = G['h0'].get(k)
            if q is None:
                continue
            for x in q:
                rows.append((r['type'], r['R'], r['grp'], int(r['t'] // 5), x))
        stats[ds] = (rows, G['h1'])
    L += ['## T1 / T3: H0 call rate (clear track)', '', '| dataset | frame type | tiers | queries | raw blob rate | called rate | Wilson 95 % (called) |', '|---|---|---|---|---|---|---|']
    res = {}
    for ds, (rows, _) in stats.items():
        for g in ('all', 'T', 'S', 'C*', 'notTS'):
            for tg, tiers in (('3-4', (3, 4)), ('5-7', (5, 6, 7)), ('3-7', (3, 4, 5, 6, 7))):
                sel = [x for tp, R, grp, blk, x in rows if x[1] in tiers and (g == 'all' or (g == 'C*' and tp == 'C' and not R) or (g == 'notTS' and tp in ('C', 'T?')) or tp == g)]
                n = len(sel)
                if n == 0:
                    continue
                kr = sum(x[2] for x in sel); kc = sum(x[3] for x in sel)
                lo, hi = T.wilson(kc, n)
                res[(ds, g, tg)] = (n, kr, kc, lo, hi)
                L.append(f'| {T.DSN[ds]} | {g} | {tg} | {n} | {100 * kr / n:.2f} % | {100 * kc / n:.2f} % | {100 * lo:.2f}-{100 * hi:.2f} |')
    L.append('')
    L += ['**T1** (all clear-track queries, judged tiers pooled, called rate <= 3 % on each dataset): ' +
          '; '.join(f"{T.DSN[ds]} {100 * res[(ds, 'all', '3-7')][2] / res[(ds, 'all', '3-7')][0]:.2f} % ({'pass' if res[(ds, 'all', '3-7')][2] / res[(ds, 'all', '3-7')][0] <= 0.03 else 'FAIL'})"
                    for ds in stats if (ds, 'all', '3-7') in res), '']
    # T3
    if ('ride', 'all', '3-7') in res:
        a = res[('ride', 'all', '3-7')]
        for ds in ('rg', 'osdar'):
            if (ds, 'all', '3-7') in res:
                b = res[(ds, 'all', '3-7')]
                diff = 100 * (a[2] / a[0] - b[2] / b[0]); ov = not (a[4] < b[3] or b[4] < a[3])
                L.append(f'**T3** ride vs {T.DSN[ds]}: called rate {100 * a[2] / a[0]:.2f} % vs {100 * b[2] / b[0]:.2f} %, difference {diff:+.2f} pp, intervals overlap {ov}: '
                         f'{"pass" if (ov or abs(diff) <= 2) else "FAIL"}')
        L.append('')
    # T2
    L += ['## T2: objects kept (H1, real persons on the band, single-frame gate)', '', '| data | tiers | persons | raw blob seen | called | called / raw | person blob raw | person called |', '|---|---|---|---|---|---|---|---|']
    for ds in ('rg', 'ride'):
        if ds not in stats:
            continue
        h1 = stats[ds][1]
        for tg, tiers in (('3-4', (3, 4)), ('5-7', (5, 6, 7)), ('3-7', (3, 4, 5, 6, 7))):
            sel = [x for x in h1 if x[3] in tiers]
            if not sel:
                continue
            kr, kc, pr, pc = sum(x[4] for x in sel), sum(x[5] for x in sel), sum(x[6] for x in sel), sum(x[7] for x in sel)
            L.append(f'| {"RailGoerl24 persons (T2)" if ds == "rg" else "ride labelled persons (report only)"} | {tg} | {len(sel)} | {kr} ({100 * kr / len(sel):.0f} %) | {kc} ({100 * kc / len(sel):.0f} %) | '
                     f'{(kc / kr if kr else float("nan")):.2f} | {pr} | {pc} |')
    L.append('')
    h1 = stats['rg'][1] if 'rg' in stats else []
    sel = [x for x in h1 if x[3] >= 3]
    if sel:
        kr, kc = sum(x[4] for x in sel), sum(x[5] for x in sel)
        L.append(f'**T2** (called / raw >= 0.8 at judged tiers pooled): {kc / kr:.2f} ({"pass" if kc / kr >= 0.8 else "FAIL"}; {kc} of {kr} blobs kept)')
    js = {}
    r3 = {ds: res[(ds, 'all', '3-7')] for ds in stats if (ds, 'all', '3-7') in res}
    rate = lambda x: x[2] / x[0]
    js['T1'] = dict(text='gated call rate on all clear-track queries <= 3 % (ride / RailGoerl24 / OSDaR23)', value=' / '.join(f'{100 * rate(r3[d]):.2f} %' for d in r3),
                    **{'pass': all(rate(r3[d]) <= 0.03 for d in r3)})
    t3 = []
    for ds in ('rg', 'osdar'):
        if ds in r3 and 'ride' in r3:
            a_, b_ = r3['ride'], r3[ds]
            t3.append(abs(100 * (rate(a_) - rate(b_))) <= 2 or not (a_[4] < b_[3] or b_[4] < a_[3]))
    js['T3'] = dict(text='ride vs external called rate: <= 2 pp or overlapping intervals', value=f'{sum(t3)} of {len(t3)}', **{'pass': all(t3)})
    sel = [x for x in h1 if x[3] >= 3]
    kr, kc = sum(x[4] for x in sel), sum(x[5] for x in sel)
    if kr:
        js['T2'] = dict(text='RailGoerl24 persons: called / raw blob >= 0.8', value=f'{kc / kr:.2f}', **{'pass': kc / kr >= 0.8})
    json.dump(js, open(os.path.join(os.path.dirname(OUT), f'blob_study_transfer{SUF}.json'), 'w', encoding='utf-8'), indent=1)
    open(os.path.join(os.path.dirname(OUT), f'blob_study_transfer{SUF}.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('ds', nargs='?')
    a = ap.parse_args()
    collect(a.ds) if a.cmd == 'collect' else table()
