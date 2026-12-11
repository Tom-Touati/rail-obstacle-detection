"""Join the first set and the A2 extras (pixel-free sets and features): python merge.py n2_meta.pkl feats extra_meta.pkl feats_extra out_meta.pkl out_feats"""
import os, pickle, sys
import numpy as np
import score  # noqa: F401
a, fa, b, fb, o, fo = sys.argv[1:]; A, B = pickle.load(open(a, 'rb')), pickle.load(open(b, 'rb')); os.makedirs(fo, exist_ok=True); ia, ib = np.load(f'{fa}/index.npy'), np.load(f'{fb}/index.npy'); ib = ib.copy(); ib[:, 0] += len(A)
pickle.dump(A + B, open(o, 'wb')); np.save(f'{fo}/index.npy', np.concatenate([ia, ib]))
for f in os.listdir(fa):
    if f.endswith('.npy') and f not in ('index.npy', 'shape.npy'):
        np.save(f'{fo}/{f}', np.concatenate([np.load(f'{fa}/{f}'), np.load(f'{fb}/{f}')]))
    elif f.endswith('.npz'):
        open(f'{fo}/{f}', 'wb').write(open(f'{fa}/{f}', 'rb').read())
print(len(A), len(B), len(ia), len(ib))
