"""Study exp/accum-text, part A (offline, on the far-crop log of a v38e play with A30_FARLOG): a per-track leaky sum of the far crop's per-picture
person evidence against the single-picture level FAR_T = 0.025. The accumulator's level is set on EXTERNAL person-free packages only, at the same
per-picture false-positive rate as the single-picture level there. The ride is only read, never used to set anything. Never reads evaluate.py.
    python accum_study.py FARDIR OUT.json
Per-picture evidence l = clip(ln(s / FAR_T), -L_CLIP, L_CLIP) (0 at the current level); A_t = d * A_(t-1) + l_t, d = 0.5 ** (0.2 / HALF_S), A in [-CAP, CAP];
a picture in which the track is not cropped only decays A. 'person' (far crop) while A >= level."""
import glob, json, os, sys
import numpy as np

FAR_T, HALF_S, DT, L_CLIP, CAP = 0.025, 1.0, 0.2, 3.0, 8.0           # numbers fixed before any score was looked at
FREE = ['x_rg11_A', 'x_rg12_A', 'x_rg13_A', 'x_rg14_A', 'x_rg54_A', 'x_rg55_A', 'x_rg57a_A']     # external, no person on the track
PERS = ['x_rg05a_A', 'x_rg05a_B', 'x_rg60_B', 'x_rgs29_B', 'x_rg46_A', 'x_rg48_A']           # external, persons (46 / 48 lying: the far crop is a standing-person look)


def read(fardir):
    """-> {pk: {tid: [(frame, z, s)]}}"""
    out = {}
    for p in sorted(glob.glob(os.path.join(fardir, '*.jsonl')), key=lambda p: ('redo' in p, p)):     # a redo file (a clean replay) is read last
        # far_bodies is called 1-2 times per picture (the marker is per call): a block identical to the one before it is the same picture again
        pk = None; f = 0; blk = []; prev = None

        def flush():
            nonlocal f, prev
            if blk != prev or not blk:
                f += 1
                for t, z, s in blk: out[pk].setdefault(t, []).append((f, z, s))
            prev = list(blk); blk.clear()
        for line in open(p, encoding='utf-8'):
            d = json.loads(line)
            if 'pk' in d:
                if pk is not None: flush()
                pk = d['pk']; f = 0; out[pk] = {}; blk.clear(); prev = None          # a package played again: its last play counts
            elif 'frame' in d: flush() if pk is not None else None
            else: blk.append((d['tid'], d['z'], d['s']))
        if pk is not None: flush()
    return out


def accum(seq):
    """[(frame, z, s)] -> [(frame, z, s, A)] (max s per frame; decay over frames without a crop)"""
    by = {}
    for f, z, s in seq: by[f] = (z, max(by.get(f, (z, -1.0))[1], s))
    d = 0.5 ** (DT / HALF_S); A = 0.0; last = None; res = []
    for f in sorted(by):
        z, s = by[f]
        if last is not None: A *= d ** (f - last - 1)
        A = float(np.clip(d * A + np.clip(np.log(max(s, 1e-6) / FAR_T), -L_CLIP, L_CLIP), -CAP, CAP)); last = f; res.append((f, z, s, A))
    return res


def first(res, key, lvl):
    on = [r for r in res if key(r) >= lvl]
    return None if not on else round(on[0][1], 1)


def main(fardir, outp):
    D = read(fardir); T = {pk: {tid: accum(q) for tid, q in tr.items()} for pk, tr in D.items()}
    free = [r for pk in FREE if pk in T for res in T[pk].values() for r in res]
    fpr1 = float(np.mean([r[2] > FAR_T for r in free])) if free else None
    A = np.array([r[3] for r in free]); lvl = float(np.quantile(A, 1 - fpr1)) if free and fpr1 > 0 else float(A.max() + 1e-6) if free else None
    lvl = max(lvl, 1e-6)
    J = dict(numbers=dict(FAR_T=FAR_T, HALF_S=HALF_S, L_CLIP=L_CLIP, CAP=CAP), free_pictures=len(free), fpr_single=fpr1, level_accum=lvl,
             fpr_accum=float(np.mean(A >= lvl)) if free else None, tracks={})
    for pk, tr in T.items():
        for tid, res in tr.items():
            J['tracks'][f'{pk}/{tid}'] = dict(n=len(res), z0=round(res[0][1], 1), z1=round(res[-1][1], 1), first_single=first(res, lambda r: r[2] if r[2] > FAR_T else -1, 0.0),
                                              first_accum=first(res, lambda r: r[3], lvl), pics_single=int(sum(r[2] > FAR_T for r in res)), pics_accum=int(sum(r[3] >= lvl for r in res)),
                                              series=[[r[0], round(r[1], 1), round(r[2], 4), round(r[3], 3)] for r in res])
    # free tracks named 'person' by each rule (any picture)
    J['free_tracks_single'] = [k for k, v in J['tracks'].items() if k.split('/')[0] in FREE and v['pics_single']]
    J['free_tracks_accum'] = [k for k, v in J['tracks'].items() if k.split('/')[0] in FREE and v['pics_accum']]
    json.dump(J, open(outp, 'w', encoding='utf-8'), indent=1)
    print('free pictures', len(free), 'fpr single', fpr1, 'level', round(lvl, 3), 'fpr accum', J['fpr_accum'])
    for k, v in J['tracks'].items(): print(k, v['n'], v['z0'], v['z1'], 'single', v['first_single'], v['pics_single'], 'accum', v['first_accum'], v['pics_accum'])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
