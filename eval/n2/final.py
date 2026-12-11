"""Chosen option, trained on TRAIN only: python final.py all_meta.pkl feats_all ride_meta.pkl feats_ride outdir   -> identity_model.json, final_p.npz, ride_p.npz"""
import json, os, sys
import numpy as np
meta, F, rmeta, RF, out = sys.argv[1:]; C, T = 0.001, None
import score as S
D = S.Data(meta, F); tr = (D.split == 'train') & D.up; dv = (D.split == 'dev') & D.now & D.up; X_ = lambda D, F: np.c_[np.concatenate([np.load(f'{F}/dino_{k}.npy')[:, 384:] for k in ('3.0', '1.8')], 1), S.size_feat(D)]
X = X_(D, F); f = S.fit_lr(X[tr], D.y[tr], D.weights(tr)[tr], C); z = f(X); T = S.temper(z[dv], D.y[dv], D.weights(dv)[dv]); mu, sd, W, b, cl = f.model; os.makedirs(out, exist_ok=True)
r = lambda a: [float(f'{v:.5g}') for v in np.ravel(a)]
json.dump(dict(source='eval/n2/final.py: logistic regression on frozen DINOv2-small patch vectors (mean over 0.6 x 1.0 person heights at the place, crops of 3.0 and 1.8 person heights, then ln(height px / 20)); TRAIN of eval/n2 only, temperature from DEV',
               classes=[S.CL[c] for c in cl], mean=r(mu), sd=r(sd), weights=[r(W[:, k]) for k in range(W.shape[1])], offset=r(b), temperature=round(T, 4)), open(f'{out}/identity_model.json', 'w'))
np.savez_compressed(f'{out}/final_p.npz', p=S.softmax(z / T).astype(np.float32)); R = S.Data(rmeta, RF); np.savez_compressed(f'{out}/ride_p.npz', p=S.softmax(f(X_(R, RF)) / T).astype(np.float32), v=S.v25_scores(R)[0]); print('T', T)
