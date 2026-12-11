"""N23: error of a horizon series against the label-free truth. err(t, Z) = g_truth - horizon (rows)."""
import os, sys
import numpy as np
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'n23')
F = 10994.
b = np.load(os.path.join(OUT, 'base.npz')); B = b['base']; ROT = b['rot']; T = np.load(os.path.join(OUT, 'truth.npz')); ZS = T['Z']; R = T['R']; N = len(B)
odo = np.maximum.accumulate(B[:, 1])
_ok = (R[:, :, 2] > .4) & (R[:, :, 2] - R[:, :, 3] > .08) & (R[:, :, 4] == 0)
G = np.where(_ok, R[:, :, 0], np.nan)
for k, Z in enumerate(ZS):                                      # stretch touches persons / tripod -> out
    G[k, (odo + 1.25 * Z > 1135) & (odo + .82 * Z < 1230)] = np.nan
import warnings; warnings.simplefilter('ignore')
med = np.array([np.nanmedian(G[max(0, k - 1):k + 2], 0) for k in range(len(ZS))])
G = np.where(np.abs(G - med) <= 3, G, np.nan)
SEL = [k for k, Z in enumerate(ZS) if Z >= 100]
DEV, CHK = slice(0, 450), slice(450, N)
rob = lambda x: 1.4826 * np.nanmedian(np.abs(x - np.nanmedian(x)))


def report(name, H, table=False):
    """H: horizon per frame (N,) or per distance (len(ZS), N)"""
    H = np.broadcast_to(H, G.shape); E = G - H; c0 = np.nanmedian(E[SEL][:, DEV]); o = [name]
    for s in (DEV, CHK):
        e = E[SEL][:, s]; o += [np.nanstd(e), rob(e), np.sqrt(np.nanmean((e - c0) ** 2)), np.isfinite(e).sum()]
    e = E[SEL][:, CHK]; blk = np.array([np.nanmedian(e[:, a:a + 50]) for a in range(0, e.shape[1] - 49, 50)]); dr = np.nanmax(blk[:6]) - np.nanmin(blk[:6])
    print(f'{name:34s} DEV sd {o[1]:.2f} mad {o[2]:.2f} rms {o[3]:.2f} n{o[4]} | CHECK sd {o[5]:.2f} mad {o[6]:.2f} rms {o[7]:.2f} n{o[8]} | const {c0:+.1f} drift60 {dr:.1f}')
    if table:
        for k in SEL:
            Z = ZS[k]; m = []
            for s in (DEV, CHK):
                h = H[k, s] + c0; z = F / np.maximum(F / Z + G[k, s] - h, 1.); m += [f'sd {np.nanstd(E[k, s]):.2f} bias {np.nanmedian(E[k, s]) - c0:+.2f} metres(med abs) {np.nanmedian(np.abs(z - Z)):.1f}']
            print('     ', int(Z), ' | '.join(m))
    return c0, E
