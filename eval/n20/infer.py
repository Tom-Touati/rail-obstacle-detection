"""N20 scores of an evaluation set: python infer.py set.pkl run_dir|dinov2_n2 out.npz [--frames 3]. Saves per sample the highest person / object log-odds in v25's gate, for one frame and the mean of the aligned maps."""
import argparse, json, pickle, sys, time
import numpy as np
import torch
import common as C
from camera_tol import tol
import net as NN


def amat(s, k=0):
    """network px -> patch px of frame k"""
    h = C.HK / s['Z'] / NN.PX; U = np.array([[h, 0, 48 - h * NN.FX], [0, h, 70 - h * NN.FY], [0, 0, 1]]); return (np.linalg.inv(s['M'][k]) @ U)[:2]


def run(net, S, K, bs=128, maps=False):
    out = []; dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    for j in range(0, len(S), bs):
        b = S[j:j + bs]; T = [tol(s['Z']) for s in b]; hp, tv, tu = (torch.tensor(v, dtype=torch.float32, device=dev) for v in ([C.HK / s['Z'] for s in b], [t[0] for t in T], [t[1] for t in T])); z = []
        for k in range(K):
            x = torch.from_numpy(np.stack([s['frames'][min(k, len(s['frames']) - 1)] for s in b])).to(dev).permute(0, 3, 1, 2).flip(1).float(); A = torch.tensor(np.stack([amat(s, min(k, len(s['frames']) - 1)) for s in b]), dtype=torch.float32, device=dev)
            with torch.no_grad(), torch.autocast(dev, dtype=torch.float16, enabled=dev == 'cuda'):
                z.append(net(NN.norm(NN.sample(x, A).clamp(0, 255))).float())
        m = torch.stack(z).mean(0); out.append(m.cpu().numpy() if maps else torch.stack([NN.gate_max(m[:, c], hp, tv, tu) for c in (0, 1)], 1).cpu().numpy())
    return np.concatenate(out)


def load(d):
    J = json.load(open(d + '/log.json')); n = NN.make(J['net'], False); n.load_state_dict({k: v.float() if v.is_floating_point() else v for k, v in torch.load(d + '/net.pt', map_location='cpu', weights_only=True).items()}); return n.eval().to('cuda' if torch.cuda.is_available() else 'cpu')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('set'); ap.add_argument('run'); ap.add_argument('out'); ap.add_argument('--frames', type=int, default=1); a = ap.parse_args(); S = pickle.load(open(a.set, 'rb')); t0 = time.time()
    if a.run == 'dinov2_n2':                                               # N2's stored model, read at the place as N2 does
        from identity import Identity
        import cv2
        I = Identity(); r = []
        for s in S:
            im = cv2.warpAffine(s['frames'][0], (np.array([[1, 0, 32], [0, 1, 40], [0, 0, 1.]]) @ s['M'][0])[:2], (160, 160), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101); d = I(im, [(80, 110, C.HK / s['Z'])])[0]; r.append((d['person'] - np.log(max(1e-9, 1 - np.exp(d['person']))), d['person_llr']))
        np.savez(a.out, s1=np.array(r))
    else:
        n = load(a.run); r = dict(s1=run(n, S, 1))
        if a.frames > 1:
            r['s3'] = run(n, S, a.frames); r['has3'] = np.array([len(s['frames']) >= a.frames for s in S])
        np.savez(a.out, **r)
    print(a.run, len(S), round(time.time() - t0, 1), 's')
