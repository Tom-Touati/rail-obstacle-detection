"""Person maps of the N6/N7 set. One process, batch of 8, under 4 GB. python eval/n6/gpu.py n6_set.pkl maps --jobs x4:far,dark,real:1 x4:fresh:3 ...   (variant:groups:frames)
Output maps/<variant>_<frame>.npz: idx, maps (float16, 96 x 96, person probability per source px)."""
import argparse, os, pickle, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
from farcrop import canvas, crop  # noqa: E402
from v25_far_gpu import Net  # noqa: E402
FOOT = np.array([48.0, 70.0, 1.0]); shift = lambda x, y: np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], float)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('set'); ap.add_argument('out'); ap.add_argument('--jobs', nargs='+'); a = ap.parse_args(); S = pickle.load(open(a.set, 'rb')); os.makedirs(a.out, exist_ok=True); net = Net(); tot = time.time()
    for job in a.jobs:
        var, groups, nf = job.split(':'); groups = groups.split(',')
        for k in range(int(nf)):
            p = os.path.join(a.out, f'{var}_{k}.npz'); old = dict(np.load(p)) if os.path.exists(p) else dict(idx=np.zeros(0, int), maps=np.zeros((0, 96, 96), np.float16))
            ix = [i for i, s in enumerate(S) if s['group'] in groups and len(s['frames']) > k and not (var[1] == '8' and s['Z'] < 450) and i not in set(old['idx'].tolist())]; out = []; net.sec = net.n = 0; cpu = 0.0; t0 = time.time()
            for j in range(0, len(ix), 8):
                t1 = time.time(); X = []
                for i in ix[j:j + 8]:
                    M = S[i]['M'][k]; c = np.linalg.inv(M) @ FOOT; X.append(crop(S[i]['frames'][k], shift(48 - c[0], 70 - c[1]), var))      # each frame in its own pixels (v25)
                cpu += time.time() - t1; out += [canvas(m[0], var).astype(np.float16) for m in net.maps(X)]
            if ix:
                np.savez_compressed(p, idx=np.concatenate([old['idx'], ix]), maps=np.concatenate([old['maps'], np.stack(out)]))
                print(f'{job} frame {k}: {len(ix)} crops, GPU {1000 * net.sec / net.n:.1f} ms, CPU {1000 * cpu / net.n:.2f} ms per crop, wall {time.time() - t0:.0f} s', flush=True)
    print('peak GPU memory MB', net.t.cuda.max_memory_reserved() // 2 ** 20, 'total s', round(time.time() - tot))
