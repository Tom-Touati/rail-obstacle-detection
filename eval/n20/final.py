"""N20: every method's score on one set: python final.py DIR set run_name calib.json out.npz. Sets: check, ridep (the ride's two persons), ride (its own track, projected bodies blanked).
Keys: v25, n2, new (log-odds), avg_n2 and avg_new (mean of two calibrated log-odds)."""
import json, pickle, sys
import cv2
import numpy as np
import common as C
import infer as I
import net as NN
from camera_tol import tol
from score import n6curve, v25_scores


def free(s, hp):
    """96 x 96: foot places whose person box does not touch a projected far figure"""
    y, x = np.mgrid[0:96, 0:96]; ok = np.ones((96, 96), bool)
    for bx, by, h, w in s['bodies']:
        ok &= ~((abs(x - bx) < .5 * w + .3 * hp + 2) & (y > by - h - 3) & (y - 1.0 * hp < by + 3))
    return ok


def main():
    D, st, run, cal, out = sys.argv[1:]; S = pickle.load(open(f'{D}/{st}.pkl', 'rb')); cal = json.load(open(cal)); Z = np.array([s['Z'] for s in S]); n = I.load(run); key = run.rstrip('/').split('/')[-1]
    if st == 'ride':
        from v25_far_score import boxmean, gate
        z = np.load(f'{D}/maps_{st}/x4_0.npz'); m = I.run(n, S, 1, maps=True)[:, 0]; r = dict(v25=np.full(len(S), np.nan), new=np.full(len(S), np.nan), at=np.zeros((len(S), 2)))
        for i, s in enumerate(S):
            hp = C.HK / s['Z']; g = np.zeros((96, 96), bool); g[gate(s['Z'])] = True; g &= free(s, hp)
            if g.sum() < 30:
                continue
            r['v25'][i] = boxmean(z['maps'][i].astype(np.float32), hp)[g].max(); k = NN.PX / hp; up = cv2.resize(m[i].astype(np.float32), (112, 112), interpolation=cv2.INTER_LINEAR); w = cv2.warpAffine(up, np.float64([[k, 0, NN.FX - 48 * k], [0, k, NN.FY - 70 * k]]), (96, 96), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE); w = np.where(g, w, -99); r['new'][i] = w.max(); q = int(w.argmax()); r['at'][i] = q % 96, q // 96
        r['n2'] = np.full(len(S), np.nan)
    else:
        r = dict(v25=v25_scores(D, st, S), n2=np.load(f'{D}/dino_{st}.npz')['s1'][:, 0], new=I.run(n, S, 1)[:, 0])
    lv = n6curve(Z, np.nan_to_num(r['v25'], nan=1e-9)); L = lambda s, k: cal[k][0] * s + cal[k][1]; r['avg_n2'] = .5 * lv + .5 * L(r['n2'], 'n2'); r['avg_new'] = .5 * lv + .5 * L(r['new'], key); np.savez(out, **r); print(st, len(S), {k: round(float(np.nanmedian(v)), 3) for k, v in r.items() if v.ndim == 1})


if __name__ == '__main__':
    main()
