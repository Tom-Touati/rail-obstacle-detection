"""Fit the camera cue likelihood-ratio table solution/cue_llr.json (an artefact loaded by the solution).

H0 (clear track): the ORIGINAL frames of the pre-registered block 0-449, cues read at random ranges
    (log-uniform 25-1000 m), excluding +-30 m around every labelled object (eval/labels/objects.json).
H1 (object on the track): the synthetic fit set (eval/synth/fit), one pasted person per frame from the NEAR
    person's cut-outs (half colour-shifted), cues read at the paste range.
Segmentation for both: the same Mask2Former model (tools/rails/segment_rails.py); H1 is re-segmented after pasting.

Per pixel-size tier (height of a 1.7 m person in px, tiers 0-10, 10-16, 16-30, 30+):
    llr(cell) = log P(cell | H1) / P(cell | H0), both shrunk toward the pooled distribution (20 pseudo-counts,
    so equal distributions give 0 and thin cells give small ratios), clipped to +-3.
kappa: the per-frame llr of successive frames at the same place is correlated; kappa = (1 - rho) / (1 + rho)
    from the lag-1 autocorrelation rho of H0 sequences (fixed places followed over consecutive frames).

    python eval/fit_cue_llr.py [--h1-seg eval/synth/fit/seg]
Writes solution/cue_llr.json and eval/out/cue_llr_fit.md. Nothing here uses the scored objects' frames
beyond the exclusion zones, and nothing uses evaluate.py.
"""
import argparse
import json
import math
import os
import sys

import numpy as np
from PIL import Image

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution')); sys.path.insert(0, os.path.dirname(__file__))
import params as P  # noqa: E402
from camera import FrameView  # noqa: E402
import confidence as C  # noqa: E402
import label_crops as LC  # noqa: E402
from perception import optimal_assignment  # noqa: E402

BLOCK = range(0, 450)
BLOBS, GAPS, WIDTHS = ('none', 'thing', 'person'), ('na', 'lo', 'mid', 'hi'), ('na', 'normal', 'wide', 'very_wide')
rng = np.random.default_rng(7)
MIN_COUNT = 3   # cells with fewer raw observations carry no evidence
ALPHA = 20.0   # pseudo-counts of the shrinkage toward the pooled cell distribution


def view_from(seg_dir, stem):
    lab = np.array(Image.open(os.path.join(seg_dir, 'labels', stem + '.png')))
    rail = np.array(Image.open(os.path.join(seg_dir, 'rail', stem + '.png')))
    return FrameView(lab, rail)


def cues_as_runtime(v, Z, other_Z):
    """Cues at range Z computed exactly as at run time: blobs are first assigned jointly to the query object and the
    other objects present at that frame (labelled objects / radar objects), and only the query's blobs count (M15)."""
    objs = [('q', Z)] + [(f'o{k}', z) for k, z in enumerate(other_Z) if z > 5]
    cands = {}
    for tid, z in objs:
        cs = v.candidates(z)
        for c in cs:
            c['cost'] = c['score'] + 2.0 * abs(math.log(max(c['ratio'], 1e-3)))
        cands[tid] = cs
    best = optimal_assignment([t for t, _ in objs], cands, P.UNMATCHED_COST)
    taken = set(c['k'] for c in best.values())
    mine = [best['q']] if 'q' in best else []
    for c in sorted(cands['q'], key=lambda c: c['cost']):
        if c['k'] not in taken and mine:
            taken.add(c['k']); mine.append(c)
    return v.cues(Z, mine)


def tier(hp):
    t = 0
    for k, e in enumerate(C.TIERS):
        if hp >= e:
            t = k
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--h0-seg', default=os.path.join(PKG, 'tools', 'rails', 'seg_m2f'))
    ap.add_argument('--h1-seg', default=os.path.join(PKG, 'eval', 'synth', 'fit', 'seg'))
    ap.add_argument('--per-frame', type=int, default=6)
    ap.add_argument('--calibrate-on', default='both', choices=['both', 'near', 'far'])
    ap.add_argument('--out', default=os.path.join(PKG, 'solution', 'cue_llr.json'))
    a = ap.parse_args()
    objs = [o['s_label_m'] for o in json.load(open(os.path.join(PKG, 'eval', 'labels', 'objects.json')))['objects']]

    h0, h1 = [], []                     # (tier, blob, gap, width)
    seq_places = rng.uniform(np.log(25), np.log(1000), 150)
    seq = {}                            # place -> list of (frame, cells)
    for i in BLOCK:
        _, t, f = LC.frames[i]
        stem = os.path.splitext(os.path.basename(f))[0]
        odo = LC.ride.at(t - LC.LAT_MS)['odo']
        v = view_from(a.h0_seg, stem)
        Zs = list(np.exp(rng.uniform(np.log(25), np.log(1000), a.per_frame)))
        for Z in Zs:
            if any(abs(Z + odo - s) < 30 for s in objs):
                continue
            c = cues_as_runtime(v, Z, [s - odo for s in objs])
            if c is None:
                continue
            h0.append((tier(c['hp']),) + C.cue_cells(c))
        # sequences at fixed earth positions for the autocorrelation (positions chosen ahead of frame 0)
        for k, lz in enumerate(seq_places):
            s = 60.0 + math.exp(lz)
            Z = s - odo
            if Z < 25 or any(abs(s - so) < 30 for so in objs):
                continue
            c = cues_as_runtime(v, Z, [so - odo for so in objs])
            if c is not None:
                seq.setdefault(k, []).append((i, tier(c['hp']), C.cue_cells(c)))
    meta = json.load(open(os.path.join(PKG, 'eval', 'synth', 'fit', 'meta.json')))
    for m in meta:
        if not m['pasted']:
            continue
        v = view_from(a.h1_seg, m['stem'])
        odo_m = LC.ride.at(m['time_ms'] - LC.LAT_MS)['odo']
        c = cues_as_runtime(v, m['Z_cam'], [s - odo_m for s in objs])
        if c is None:
            continue
        h1.append((tier(c['hp']),) + C.cue_cells(c) + (m['hue_shifted'],))

    # Realism (audit M13): the pastes are seen more often than the real persons at the same pixel size. Per tier, the
    # H1 rate of "a blob is seen" is recalibrated to the rate observed on the REAL persons (one number per tier,
    # from the labelled persons: in-sample, DECISIONS #18); which cells a seen / unseen object falls in still comes
    # from the pastes. --calibrate-on near|far gives the leave-one-person-out variants.
    real = {}
    persons_all = json.load(open(os.path.join(PKG, 'eval', 'labels', 'objects.json')))['objects']
    persons = [o for o in json.load(open(os.path.join(PKG, 'eval', 'labels', 'objects.json')))['objects']
               if o['class'] == 'person' and (a.calibrate_on == 'both' or o['name'] == 'person_' + a.calibrate_on)]
    for i in range(len(LC.frames)):
        _, t, f = LC.frames[i]
        stem = os.path.splitext(os.path.basename(f))[0]
        odo = LC.ride.at(t - LC.LAT_MS)['odo']
        v = None
        for o in persons:
            Z = o['s_label_m'] - odo
            if Z < 25 or Z > 1000:
                continue
            v = v or view_from(a.h0_seg, stem)
            c = cues_as_runtime(v, Z, [o2['s_label_m'] - odo for o2 in persons_all if o2 is not o])
            if c is not None:
                real.setdefault(tier(c['hp']), []).append(c['person'] > 0 or c['thing'] > 0)

    def wilson(k, n, z=1.96):
        if n == 0:
            return (0.0, 1.0)
        ph = k / n; d = 1 + z * z / n; c = ph + z * z / (2 * n); r = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n))
        return ((c - r) / d, (c + r) / d)

    table = {'tiers': C.TIERS, 'joint': {}, 'width': {}, 'counts': {},
             'source': 'eval/fit_cue_llr.py: H0 original frames 0-449 random ranges (labelled objects +-30 m excluded); '
                       'H1 eval/synth/fit pastes (near-person cut-outs). shrinkage to the pooled distribution (20 pseudo-counts), clip +-3.'}
    md = ['# Cue likelihood-ratio fit', '', table['source'], '']
    for t in range(len(C.TIERS)):
        a0 = [x for x in h0 if x[0] == t]; a1 = [x for x in h1 if x[0] == t]
        n0, n1 = len(a0), len(a1)
        table['counts'][str(t)] = {'h0': n0, 'h1': n1}
        joint, width = {}, {}
        cells = [f'{b}|{g}' for b in BLOBS for g in GAPS]
        def llr(k0, k1, q):
            # shrink both distributions toward the pooled one (q): equal distributions give exactly 0, small
            # samples give small ratios; ALPHA pseudo-counts
            p1 = (k1 + ALPHA * q) / (n1 + ALPHA); p0 = (k0 + ALPHA * q) / (n0 + ALPHA)
            return round(float(np.clip(math.log(p1 / p0), -3, 3)), 3) if q > 0 else 0.0
        ps = sum(x[1] != 'none' for x in a1) / max(1, n1)
        r = real.get(t, []); rr = sum(r) / len(r) if r else ps
        rr_c = min(max(rr, 0.5 / max(1, len(r))), 1 - 0.5 / max(1, len(r))) if r else ps
        w_blob = rr_c / ps if ps > 0 else 0.0
        w_none = (1 - rr_c) / (1 - ps) if ps < 1 else 0.0
        lo_, hi_ = wilson(sum(r), len(r))
        table.setdefault('realism', {})[str(t)] = {'paste_blob_rate': round(ps, 3), 'n_paste': n1, 'real_blob_rate': round(rr, 3),
                                                   'n_real': len(r), 'real_ci95': [round(lo_, 3), round(hi_, 3)]}
        for cell in cells:
            k0 = sum(1 for x in a0 if f'{x[1]}|{x[2]}' == cell); k1 = sum(1 for x in a1 if f'{x[1]}|{x[2]}' == cell)
            k1w = k1 * (w_none if cell.startswith('none|') else w_blob)
            # fewer than MIN_COUNT raw observations in the cell (both hypotheses): no evidence. The shrinkage alone
            # turned 0-2 counts into +1.4 at > 600 m and credited far, unrelated blobs to radar tracks (synth_v10)
            joint[cell] = llr(k0, k1w, (k0 + k1 + 0.5) / (n0 + n1 + 0.5 * len(cells))) if (k0 + k1) >= MIN_COUNT else 0.0
        for w in WIDTHS:
            k0 = sum(1 for x in a0 if x[3] == w); k1 = sum(1 for x in a1 if x[3] == w)
            width[w] = 0.0 if (w == 'na' or k0 + k1 < MIN_COUNT) else llr(k0, k1, (k0 + k1 + 0.5) / (n0 + n1 + 0.5 * len(WIDTHS)))
            # 'na' (band not followed at that row) mostly encodes the band's reach, not the object: no evidence
        table['joint'][str(t)] = joint; table['width'][str(t)] = width
        hp_lo = C.TIERS[t]; hp_hi = C.TIERS[t + 1] if t + 1 < len(C.TIERS) else None
        zr = f"{P.F_PX * 1.7 / hp_hi:.0f}-{P.F_PX * 1.7 / hp_lo:.0f} m" if hp_hi and hp_lo else (
            f"> {P.F_PX * 1.7 / hp_hi:.0f} m" if hp_hi else f"< {P.F_PX * 1.7 / hp_lo:.0f} m")
        md += [f'## tier {t}: person {hp_lo:g}-{hp_hi or "inf"} px ({zr}); n H0 = {n0}, n H1 = {n1}', '',
               f'blob seen: pastes {ps:.2f} (n {n1}), real persons {rr:.2f} (n {len(r)}, 95 % {lo_:.2f}-{hi_:.2f}); '
               f'H1 recalibrated to the real rate', '',
               '| cell | H0 share | H1 share | llr |', '|---|---|---|---|']
        for cell in cells:
            k0 = sum(1 for x in a0 if f'{x[1]}|{x[2]}' == cell); k1 = sum(1 for x in a1 if f'{x[1]}|{x[2]}' == cell)
            if k0 or k1:
                md.append(f'| {cell} | {k0 / max(1, n0):.3f} | {k1 / max(1, n1):.3f} | {joint[cell]:+.2f} |')
        md += ['', 'width: ' + ', '.join(f'{w} {width[w]:+.2f}' for w in WIDTHS), '']
        # colour-shift check: does the H1 blob category depend on the vest colour?
        for hs in (False, True):
            b = [x for x in a1 if x[4] == hs]
            if b:
                md.append(f"- H1 {'colour-shifted' if hs else 'original colour'}: n {len(b)}, person blob "
                          f"{sum(x[1] == 'person' for x in b) / len(b):.2f}, any blob {sum(x[1] != 'none' for x in b) / len(b):.2f}")
        md.append('')

    # kappa from H0 sequences: lag-1 autocorrelation of the per-frame llr at fixed places
    C.TABLE = dict(table, kappa=1.0)
    xs, ys = [], []
    for k, lst in seq.items():
        vals = [(i, C.TABLE['joint'][str(t)][f'{b}|{g}'] + C.TABLE['width'][str(t)][w]) for i, t, (b, g, w) in lst]
        for (i1, x1), (i2, x2) in zip(vals, vals[1:]):
            if i2 == i1 + 1:
                xs.append(x1); ys.append(x2)
    rho = float(np.corrcoef(xs, ys)[0, 1]) if len(xs) > 10 else 0.0
    kappa = float(np.clip((1 - rho) / (1 + rho), 0.15, 1.0))
    table['kappa'] = round(kappa, 3)
    table['kappa_note'] = f'lag-1 autocorrelation of per-frame llr on H0 sequences rho = {rho:.3f} (n pairs {len(xs)})'
    md += [f'kappa = {kappa:.3f} ({table["kappa_note"]})']
    json.dump(table, open(a.out, 'w'), indent=1)
    os.makedirs(os.path.join(PKG, 'eval', 'out'), exist_ok=True)
    open(os.path.join(PKG, 'eval', 'out', 'cue_llr_fit' + ('' if a.calibrate_on == 'both' else '_' + a.calibrate_on) + '.md'), 'w').write('\n'.join(md) + '\n')
    print('\n'.join(md))


if __name__ == '__main__':
    main()
