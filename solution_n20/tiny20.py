"""N20b: the tiny-person network (N20, eval/out/n20_results.md) on the places of the far crop pass, and the evidence of its average with v25's crop score.
Switch N20_AVG (default 0 = N9 / v25 exactly). Weights tiny20.pt (2.9 M parameters, ResNet-18 without its last stage), numbers avg20.json (fitted on outside data, eval/n20/fit_avg.py)."""
import json
import math
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ON = os.environ.get('N20_AVG', '0') == '1'
N, PX, FX, FY = 112, 32.0, 56.0, 78.0             # network picture, px per 1.7 m, the place in it
J = json.load(open(os.path.join(HERE, 'avg20.json'), encoding='utf-8')); C6 = json.load(open(os.path.join(HERE, 'far_llr.json'), encoding='utf-8'))['curves']['3']


class Tiny:
    """BGR frame, foot points, person heights (px) -> maps of person log-odds, 28 x 28 cells of 4 network px"""
    def __init__(self):
        import torch
        from tiny20_net import R18
        self.t = torch; self.dev = 'cuda' if torch.cuda.is_available() else 'cpu'; w = torch.load(os.path.join(HERE, 'tiny20.pt'), map_location='cpu', weights_only=True)
        self.net = R18(False); self.net.load_state_dict({k: v.float() if v.is_floating_point() else v for k, v in w.items()}); self.net.eval().to(self.dev)

    def __call__(self, image, feet, hps):
        from tiny20_net import norm, sample
        t = self.t; x = t.from_numpy(image).to(self.dev).permute(2, 0, 1).flip(0)[None].float(); out = []
        with t.no_grad(), t.autocast(self.dev, dtype=t.float16, enabled=self.dev == 'cuda'):
            A = t.tensor([[[h / PX, 0, f[0] - FX * h / PX], [0, h / PX, f[1] - FY * h / PX]] for f, h in zip(feet, hps)], dtype=t.float32, device=self.dev)
            im = t.cat([sample(x, a[None]) for a in A]).clamp(0, 255); out = self.net(norm(im))[:, 0].float().cpu().numpy()
        return list(out)


def peak(m, hp, tv, tu):
    """highest log-odds in v25's gate (tv rows, tu columns, source px) -> (log-odds, du, dv) from the predicted foot point, source px"""
    z = cv2.resize(m.astype(np.float32), (N, N), interpolation=cv2.INTER_LINEAR); k = PX / hp; v, u = np.arange(N)[:, None], np.arange(N)[None]
    z = np.where((abs(v - FY) <= tv * k) & (v - FY <= 25 * k) & (abs(u - FX) <= tu * k), z, -99.0); i = int(z.argmax()); return float(z.flat[i]), (i % N - FX) / k, (i // N - FY) / k


def evidence(score, z, Z):
    """v25's crop score (mean of its aligned crops) and the network's log-odds -> (log-odds to add, 0 to limit; v25's part; the network's part)"""
    b = 'near' if Z < 450 else 'far'; a = float(np.interp(math.log(max(score, 1e-9)), C6[b]['ln_score'], C6[b]['llr'])); n = J['net'][0] * z + J['net'][1]
    return min(J['limit'], max(0.0, float(np.interp(.5 * a + .5 * n, J[b]['x'], J[b]['llr'])))), a, n
