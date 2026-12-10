"""v24 amendment A1.1: objective alignment measures, external (RailGoerl24 clean scenarios, native frames) before vs after the
label-free image alignment, against the ride's own label-free clear-track numbers.
  (a) segmenter label rates: share of rail (12) and of background labels in the lower half;
  (b) clear-track blob rate per pixel-size tier (queries as the v22 study: hp log-uniform 8-160 px, 12 per frame, seed 24, boxes' range +-25 % skipped);
  (c) person detection rate (a person blob fits the window at the annotated person's foot range, on the band, |lat| <= 1 m) per tier.
Ride numbers: eval/v24_theta_probe output (runs/probe_N5.npy: hp, thing blob, person blob), same query definition.
    python eval/v24_align_eval.py --rg <railgoerl24 dir> --seg-aligned <dir with labels/ rail/> --probe runs/probe_N5.npy --out eval/out/v24_align_eval.md
"""
import argparse, json, math, os, sys
import numpy as np
from PIL import Image
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution_v24'))
import params as P  # noqa: E402
from camera import FrameView, _bg_lut  # noqa: E402

TIERS = [8, 10, 13, 16, 20, 25, 30, 45, 161]


def wilson(k, n):
    if n == 0:
        return (float('nan'),) * 2
    p = k / n; z = 1.96; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)


def run(rg, seg, truth, sc, f, rng):
    h0 = {t: [0, 0, 0] for t in range(len(TIERS) - 1)}      # n, thing, person
    h1 = {t: [0, 0, 0] for t in range(len(TIERS) - 1)}
    lab_rail = lab_bg = nfr = 0
    for t in truth:
        lp, rp = [os.path.join(seg, d, t['stem'] + '.png') for d in ('labels', 'rail')]
        if not (os.path.isfile(lp) and os.path.isfile(rp)):
            continue
        g = sc[t['scenario']]
        for k, v in dict(F_PX=f, F_TIMES_H=f * g['h'], F_FOOT=f * (g['h'] + 0.09), CAM_H=g['h'], V_H=g['v_h'], U_VP=g['u_vp']).items():
            setattr(P, k, v)
        lab = np.array(Image.open(lp)); view = FrameView(lab, np.array(Image.open(rp)))
        low = lab[360:]
        lab_rail += float((low == 12).mean()); lab_bg += float(_bg_lut[low].mean()); nfr += 1
        zs = []
        for b in t['boxes']:
            vf = min(view.H - 1, b['box'][3]); dv = vf - view.v_h
            if dv >= 2:
                zs.append((b, P.F_FOOT / dv))
        for _ in range(12):
            hp = math.exp(rng.uniform(math.log(8), math.log(160))); Z = f * 1.7 / hp
            if any(abs(math.log(max(z, 1.0) / Z)) < 0.25 for _, z in zs) or view.row_of(Z) >= view.H - 2:
                continue
            tier = max(i for i in range(len(TIERS) - 1) if hp >= TIERS[i]) if hp >= 8 else 0
            cs = view.candidates(Z)
            h0[tier][0] += 1; h0[tier][1] += bool(cs); h0[tier][2] += any(c['person_frac'] >= 0.5 for c in cs)
        for b, Z in zs:
            if b['cls'] != 'person' or b.get('truncated'):
                continue
            uc, _ = view.centre_at(view.row_of(Z))
            lat = ((b['box'][0] + b['box'][2]) / 2 - uc) * Z / P.F_PX
            hp = P.F_PX * 1.7 / Z
            if abs(lat) > 1.0 or hp < 8 or hp >= 161:
                continue
            tier = max(i for i in range(len(TIERS) - 1) if hp >= TIERS[i])
            cs = view.candidates(Z)
            h1[tier][0] += 1; h1[tier][1] += bool(cs); h1[tier][2] += any(c['person_frac'] >= 0.5 for c in cs)
    return h0, h1, lab_rail / max(nfr, 1), lab_bg / max(nfr, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rg', required=True); ap.add_argument('--seg-aligned', required=True); ap.add_argument('--probe')
    ap.add_argument('--out', default=os.path.join(PKG, 'eval', 'out', 'v24_align_eval.md'))
    a = ap.parse_args()
    geo = json.load(open(os.path.join(PKG, 'eval', 'out', 'cue_refit_geometry.json'), encoding='utf-8'))
    f = geo['f_px']; sc = {s: g for s, g in geo['scenarios'].items() if g['clean']}
    truth = [t for t in json.load(open(os.path.join(a.rg, 'truth.json'), encoding='utf-8')) if t['scenario'] in sc]
    aligned_stems = {os.path.splitext(x)[0] for x in os.listdir(os.path.join(a.seg_aligned, 'labels'))}
    truth = [t for t in truth if t['stem'] in aligned_stems]
    res = {}
    for name, seg in (('before', os.path.join(a.rg, 'seg')), ('after', a.seg_aligned)):
        res[name] = run(a.rg, seg, truth, sc, f, np.random.RandomState(24))
    ride = None
    if a.probe:
        r = np.load(a.probe); hp, st, sp = r[:, 0], r[:, 1], r[:, 2]
        ride = {t: [int(((hp >= TIERS[t]) & (hp < TIERS[t + 1])).sum()), int(st[(hp >= TIERS[t]) & (hp < TIERS[t + 1])].sum()), int(sp[(hp >= TIERS[t]) & (hp < TIERS[t + 1])].sum())] for t in range(len(TIERS) - 1)}
    P_ = lambda k, n: '-' if n == 0 else f'{100 * k / n:.1f} % ({100 * wilson(k, n)[0]:.1f}-{100 * wilson(k, n)[1]:.1f}; n={n})'
    L = ['# v24 A1.1: domain alignment of RailGoerl24 to the ride (label-free image statistics)', '',
         f'External frames: {len(truth)} (clean scenarios, native stride-30). Segmenter label shares in the lower image half (rail / background): '
         f'before {res["before"][2]:.3f} / {res["before"][3]:.3f}, after {res["after"][2]:.3f} / {res["after"][3]:.3f}.', '',
         '## Clear-track blob rate per pixel-size tier (person height in px)', '', '| tier hp | ride | external before | external after |', '|---|---|---|---|']
    for t in range(len(TIERS) - 1):
        L.append(f'| {TIERS[t]}-{TIERS[t + 1]} | ' + (P_(ride[t][1], ride[t][0]) if ride else '-') + f' | {P_(res["before"][0][t][1], res["before"][0][t][0])} | {P_(res["after"][0][t][1], res["after"][0][t][0])} |')
    L += ['', '## Person-blob rate on clear track (person-labelled blob)', '', '| tier hp | ride | external before | external after |', '|---|---|---|---|']
    for t in range(len(TIERS) - 1):
        L.append(f'| {TIERS[t]}-{TIERS[t + 1]} | ' + (P_(ride[t][2], ride[t][0]) if ride else '-') + f' | {P_(res["before"][0][t][2], res["before"][0][t][0])} | {P_(res["after"][0][t][2], res["after"][0][t][0])} |')
    L += ['', '## External person detection by pixel-size tier (blob of any kind / person-labelled blob at the annotated foot range)', '',
          '| tier hp | before: blob | before: person | after: blob | after: person |', '|---|---|---|---|---|']
    for t in range(len(TIERS) - 1):
        b, af = res['before'][1][t], res['after'][1][t]
        L.append(f'| {TIERS[t]}-{TIERS[t + 1]} | {P_(b[1], b[0])} | {P_(b[2], b[0])} | {P_(af[1], af[0])} | {P_(af[2], af[0])} |')
    open(a.out, 'w', encoding='utf-8').write('\n'.join(L) + '\n'); print('\n'.join(L))


if __name__ == '__main__':
    main()
