import json, sys, numpy as np
def acc(path, kmax=None, zmax=400, W0=1.70):
    C = {}
    for l in open(path, encoding='utf-8'):
        e = json.loads(l)
        if kmax is not None and e['k'] > kmax: break
        for z, w, gl, wl, gr, wr, c in e['prof']:
            if z > zmax: continue
            q = int((e['odo'] + z) // 5); C.setdefault(q, []).append((z, w, gl, wl, gr, wr))
    return C
if __name__ == '__main__':
    C = acc(sys.argv[1]); 
    for q in sorted(C):
        a = np.array(C[q]); wt = 1 / a[:, 0]; near = a[a[:, 0] < 150]
        f = lambda x: 'nan' if len(x) == 0 else '%.2f' % np.median(x)
        gl = near[:, 2][near[:, 2] >= 0]; gr = near[:, 4][near[:, 4] >= 0]
        print(q * 5, len(a), 'w_all', f(a[:, 1]), 'w<150', f(near[:, 1]), 'w<80', f(a[a[:, 0] < 80][:, 1]), 'w150-400', f(a[a[:, 0] >= 150][:, 1]), 'gl', f(gl), len(gl), 'gr', f(gr), len(gr), 'n<150', len(near))
