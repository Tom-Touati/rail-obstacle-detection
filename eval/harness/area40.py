"""Switch test (user's idea): connected component of the rail-track mask that holds OUR expected track, its width inside a +-CORR m corridor
around the extrapolated axis, per row. Writes span_a40_<pkg>.jsonl in the format of the span_d0 logs (prof rows [z, width m]) so that SpanMap /
jump_rule read it unchanged (ratio = component width / the recording's own nominal one-track width).
Axis per picture: the followed band's centre from the span_d0 log, rows nearer than ZFIT m, fitted c(v) = a + b v + c v^2 and extrapolated to the far rows.
Component: mask limited to a +-6 m corridor, 8-connected components; kept = components overlapping the expected one-track band (+-0.9 m) in rows nearer than ZSEED m.
python area40.py <pkg> <span_d0 log> <package json> <out> [STRIDE] [SLAB m: 0 = one whole-picture component] [ZMAX m, default 400] [FILL 0/1]
FILL=1 (user's gap filling): per mask row inside the corridor the component is filled from its leftmost to its rightmost pixel (width axis),
so ballast between our track and a diverging / joining track counts as area."""
import json, sys, numpy as np, cv2
CORR, WIDE, HALF, ZFIT, ZSEED = 4.0, 6.0, 0.9, 120.0, 80.0
pkn, logp, pkp, outp = sys.argv[1:5]; STRIDE = int(sys.argv[5]) if len(sys.argv) > 5 else 1
SLAB = float(sys.argv[6]) if len(sys.argv) > 6 else 0.0
ZMAX = float(sys.argv[7]) if len(sys.argv) > 7 else 400.0; FILL = int(sys.argv[8]) if len(sys.argv) > 8 else 0
pk = json.load(open(pkp, encoding='utf-8')); g = pk.get('geometry') or {}
FH = g.get('F_TIMES_H', 10572.0); FP = g.get('F_PX', 4655.0); fr = {f['i']: f for f in pk['frames']}
def mpath(f):
    return f['rail'] if pkn == 'ride' else '/home/ubuntu/night_b/data/masks/own/rail/%s.png' % f['stem']
out = open(outp, 'w', encoding='utf-8')
for n, l in enumerate(open(logp, encoding='utf-8')):
    if n % STRIDE: continue
    e = json.loads(l); vh = e['vh']; rows = [r for r in e['prof'] if len(r) >= 7 and r[0] <= ZFIT]
    m = cv2.imread(mpath(fr[e['i']]), 0)
    if m is None or len(rows) < 5: continue
    m = m > 127; H, W = m.shape
    v = np.array([vh + FH / r[0] for r in rows]); c = np.array([r[6] for r in rows])
    p = np.polyfit(v, c, 2 if len(rows) >= 10 else 1)
    vv = np.arange(int(vh) + 3, H); z = FH / (vv - vh); ok = z <= ZMAX; vv, z = vv[ok], z[ok]
    cc = np.polyval(p, vv); ppm = FP / z                                                  # pixels per metre of the row
    U = np.arange(W)[None, :]; d = np.abs(U - cc[:, None]) / ppm[:, None]                 # lateral metres from our axis
    sub = m[vv] & (d <= WIDE)
    if SLAB <= 0:                                                                         # one component over the whole picture (seeded in the near rows)
        nl, lab = cv2.connectedComponents(sub.astype(np.uint8), connectivity=8)
        seed = (d <= HALF) & (z[:, None] <= ZSEED) & sub
        keep = np.unique(lab[seed]); keep = keep[keep > 0]
        comp = np.isin(lab, keep) & (d <= CORR)
    else:                                                                                 # LOCAL components: connectivity only inside slabs of SLAB m of range, each seeded by our band
        comp = np.zeros_like(sub); sl = (z // SLAB).astype(int)
        for b_ in np.unique(sl):
            rr = np.where(sl == b_)[0]; r0, r1 = rr.min(), rr.max() + 1
            nl, lab = cv2.connectedComponents(sub[r0:r1].astype(np.uint8), connectivity=8)
            keep = np.unique(lab[(d[r0:r1] <= HALF) & sub[r0:r1]]); keep = keep[keep > 0]
            comp[r0:r1] = np.isin(lab, keep) & (d[r0:r1] <= CORR)
    if FILL:                                                                              # fill each row between the component's outermost pixels
        has = comp.any(1); lo = np.argmax(comp, 1); hi = W - 1 - np.argmax(comp[:, ::-1], 1)
        comp = has[:, None] & (U >= lo[:, None]) & (U <= hi[:, None]) & (d <= CORR)
    w = comp.sum(1) / ppm; prof = []; last = None
    for zi, wi in zip(z, w):
        if last is not None and last - zi < 0.5: continue
        last = zi
        if wi > 0: prof.append([round(float(zi), 1), round(float(wi), 2)])
    out.write(json.dumps(dict(pk=pkn, k=e['k'], i=e['i'], odo=e['odo'], vh=vh, prof=prof)) + '\n')
out.close()
