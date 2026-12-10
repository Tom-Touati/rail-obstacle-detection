"""N12 silhouettes, step 1 (GPU): per window the soft maps of 4 class groups (person, pole, low or bulky object, vehicle) for the last K frames, all in the newest frame's crop geometry (one cell = one source px, foot at (48, 70)).
    python eval/n12/sil_maps.py far|n2 set.pkl out.npz [--k 5]        far = v25's FAR set, n2 = the labelled crop set of experiment N2 (person heights 30 px and less)"""
import argparse, os, pickle, sys, time
import cv2
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import v25_far_gpu as V  # noqa: E402
import torch  # noqa: E402
from n12_maps import mats  # noqa: E402
cv2.setNumThreads(1); torch.set_num_threads(1)
GROUPS = [[19, 20, 21, 22], [44, 45, 46, 47, 48, 49, 50, 37], [0, 1, 32, 33, 34, 35, 36, 38, 39, 40, 42, 51, 3, 4, 5, 6], list(range(52, 63))]          # the groups of N2 (eval/n2/features_gpu.py)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('kind'); ap.add_argument('set'); ap.add_argument('out'); ap.add_argument('--k', type=int, default=5); a = ap.parse_args(); S = pickle.load(open(a.set, 'rb')); J = []; net = V.Net()
    for i, s in enumerate(S):
        if a.kind == 'n2' and s['size'] > 30:
            continue
        J += [(i, k) for k in range(min(a.k, len(s['patches'] if a.kind == 'n2' else s['frames'])))]

    def crop(i, k):
        return V.up(S[i]['patches'][k], V.shift(48 - 80, 70 - 110)) if a.kind == 'n2' else V.up(S[i]['frames'][k], mats(S[i])[k])

    def maps(b):
        t = torch; x = t.from_numpy(np.stack(b)[..., ::-1].copy()).cuda().permute(0, 3, 1, 2).float() / 255
        with t.no_grad():
            o = net.m(pixel_values=((x - net.mean) / net.std).half()); c = o.class_queries_logits.float().softmax(-1)[..., :-1]; s = t.einsum('bqc,bqhw->bchw', c, o.masks_queries_logits.float().sigmoid()); s = s / s.sum(1, keepdim=True).clamp(min=1e-6); return t.stack([s[:, g].sum(1) for g in GROUPS], 1).half().cpu().numpy()
    t0 = time.time(); out = np.concatenate([maps([crop(*j) for j in J[q:q + 16]]) for q in range(0, len(J), 16)]); np.savez_compressed(a.out, J=np.array(J), maps=out); print(a.kind, len(J), 'crops, wall', round(time.time() - t0), 's, peak GB', round(torch.cuda.max_memory_allocated() / 2 ** 30, 2), flush=True)


if __name__ == '__main__':
    main()
