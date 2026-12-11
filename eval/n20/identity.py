"""The chosen identity step as a function: log-odds of what stands at a given place. Self-test against the stored answers: python identity.py n2_set.pkl all_meta.pkl feats_all final_p.npz
Use it for the LABEL only. `person_llr` = ln p(person) - ln p(object of any kind); `nothing` must not lower the confidence of a radar object (eval/out/n2_results.md)."""
import json, os
import cv2
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CTX = (3.0, 1.8); DINO = 'facebook/dinov2-small'


class Identity:
    def __init__(self, path=os.path.join(HERE, 'identity_model.json')):
        import torch
        from transformers import AutoModel
        self.t = torch; self.dev = 'cuda' if torch.cuda.is_available() else 'cpu'; m = AutoModel.from_pretrained(DINO).to(self.dev).eval(); self.net = m.half() if self.dev == 'cuda' else m; J = json.load(open(path, encoding='utf-8')); self.cl = J['classes']
        self.mu, self.sd, self.W, self.b, self.T = np.array(J['mean']), np.array(J['sd']), np.array(J['weights']).T, np.array(J['offset']), J['temperature']

    def __call__(self, image, places):
        """image BGR uint8; places: [(u, v, person height px)] foot points -> one dict per place: ln p per class (equal priors) and person_llr"""
        ims = []
        for u, v, hp in places:
            for k in CTX:                                                     # square of k person heights, centred on the middle of a standing person
                s = 224 / (k * hp); x0, y0 = u - .5 * k * hp, v - (.5 + .5 * k) * hp; ims.append(cv2.warpAffine(image, np.array([[s, 0, -s * (x0 + .5) - .5 + s * .5], [0, s, -s * (y0 + .5) - .5 + s * .5]]), (224, 224), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101))
        t = self.t; x = t.from_numpy(np.stack(ims)[..., ::-1].copy()).to(self.dev).permute(0, 3, 1, 2).float() / 255; x = (x - t.tensor([.485, .456, .406], device=self.dev).view(1, 3, 1, 1)) / t.tensor([.229, .224, .225], device=self.dev).view(1, 3, 1, 1)
        with t.no_grad():
            h = self.net(pixel_values=x.half() if self.dev == 'cuda' else x).last_hidden_state[:, 1:].float().view(len(x), 16, 16, -1)
        out = []
        for i, (u, v, hp) in enumerate(places):
            f = []
            for j, k in enumerate(CTX):                                       # mean of the patches over 0.6 x 1.0 person heights at the place
                q = 16 / k; f.append(h[2 * i + j, int((.5 + .5 * k - 1) * q):int(np.ceil((.5 + .5 * k) * q)), int(8 - .3 * q):int(np.ceil(8 + .3 * q))].reshape(-1, h.shape[-1]).mean(0).cpu().numpy())
            z = ((np.r_[f[0], f[1], np.log(hp / 20)] - self.mu) / self.sd @ self.W + self.b) / self.T; lp = z - np.log(np.exp(z - z.max()).sum()) - z.max(); d = dict(zip(self.cl, lp.tolist())); d['person_llr'] = d['person'] - float(np.log(np.mean([np.exp(d[c]) for c in ('pole', 'low', 'vehicle')]))); out.append(d)
        return out


if __name__ == '__main__':
    import pickle, sys, time
    S = pickle.load(open(sys.argv[1], 'rb')); ix = np.load(sys.argv[3] + '/index.npy'); p = np.load(sys.argv[4])['p']; I = Identity(); r = np.random.default_rng(0).choice(len(S), 60, False); e = []; ms = []
    for i in r:
        t0 = time.time(); d = I(S[i]['patches'][0], [(80, 110, S[i]['size'])])[0]; ms.append(time.time() - t0); k = np.where((ix[:, 0] == i) & (ix[:, 2] == 0))[0][0]; e.append(max(abs(np.exp(d[c]) - p[k, j]) for j, c in enumerate(('person', 'pole', 'low', 'vehicle', 'nothing'))))
    P4 = [(80, 110, s) for s in (45, 20, 14, 10)]; m4 = []
    for _ in range(12):
        t0 = time.time(); I(S[0]['patches'][0], P4); m4.append(time.time() - t0)
    print(f'largest difference of a probability from the stored answers {max(e):.4f}; one place {1000 * np.median(ms[5:]):.0f} ms, four places at once {1000 * np.median(m4[2:]) / 4:.0f} ms each (2 crops per place, CPU part included)')
