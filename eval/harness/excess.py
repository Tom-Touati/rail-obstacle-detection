"""User's excess detector (refinement of area40's gap filling). Per picture: the rail-mask component holding our predicted track (15 m slabs, seeded
in our band, +-6 m search, clipped to the +-4 m corridor, rows to 800 m), gap-filled across the width axis between its outermost pixels (only that
component: a parallel track that is not connected in the slab stays out). Split: EXPECTED = |lateral| <= BAND from our axis; EXCESS = the rest.
Excess accumulated in track coordinates (s = odo + range, signed lateral x) over pictures: cell 0.5 m x 0.1 m, occupied when excess holds in >= half
of the looks (>= 3); where a cell has >= 3 looks from <= 60 m (ZNEAR) only those near looks count (near looks replace far ones). Connected excess pieces (per side) measured from their OUTER edge per s column (the far rail of a diverging track; after
the fill the excess is a wedge from our band to it):
  touch     the piece reaches our band edge (min |x| <= BAND + 0.3 m) -> the touch end (the end with the smaller outer offset) = switch start
  angle     slope of the outer edge where it is 2.0-3.8 m off our axis (between our band and the corridor edge; the frog side of a turnout,
            tangent slope 1 in 5 to 1 in 14 by turnout geometry) -> accept 0.06-0.25 (1:16.7-1:4, a margin for the curved closure)
  length    s extent >= 8 m (a turnout's diverging rail is >= ~20 m long inside a 4 m corridor); end = where the outer edge reaches 3.8 m or the piece ends
  axis      median column width of the outer 1 m (outer edge minus inner edge of the piece) not used; paving fails the angle (outer edge flat at the
            corridor edge, slope ~0) and a parallel track fails it too (slope ~0)
Numbers from turnout geometry and the mask (BAND 1.1 m = half a 1.5 m rail pair + 0.35 m mask edge / axis error), nothing fitted on recordings.
python excess.py <pkg> <span_d0 log> <package json> <out json>"""
import json, sys, numpy as np, cv2
CORR, WIDE, HALF, ZFIT, ZMAX, SLAB, BAND, ZNEAR = 4.0, 6.0, 0.9, 120.0, 800.0, 15.0, 1.1, 60.0
SC, XC = 0.5, 0.1
pkn, logp, pkp, outp = (sys.argv[1:5] + [None] * 4)[:4]
pk = json.load(open(pkp, encoding='utf-8')); g = pk.get('geometry') or {}
FH = g.get('F_TIMES_H', 10572.0); FP = g.get('F_PX', 4655.0); fr = {f['i']: f for f in pk['frames']}
def mpath(f):
    return f['rail'] if pkn == 'ride' else '/home/ubuntu/night_b/data/masks/own/rail/%s.png' % f['stem']
NX = int(round(2 * CORR / XC)); LOOK = {}; EXC = {}
def picture(e):
    vh = e['vh']; rows = [r for r in e['prof'] if len(r) >= 7 and r[0] <= ZFIT]
    m = cv2.imread(mpath(fr[e['i']]), 0)
    if m is None or len(rows) < 5: return None
    m = m > 127; H, W = m.shape
    v = np.array([vh + FH / r[0] for r in rows]); c = np.array([r[6] for r in rows]); p = np.polyfit(v, c, 2 if len(rows) >= 10 else 1)
    vv = np.arange(int(vh) + 3, H); z = FH / (vv - vh); ok = z <= ZMAX; vv, z = vv[ok], z[ok]
    cc = np.polyval(p, vv); ppm = FP / z; U = np.arange(W)[None, :]; ds = (U - cc[:, None]) / ppm[:, None]; d = np.abs(ds)
    sub = m[vv] & (d <= WIDE); comp = np.zeros_like(sub); sl = (z // SLAB).astype(int)
    for b_ in np.unique(sl):
        rr = np.where(sl == b_)[0]; r0, r1 = rr.min(), rr.max() + 1
        nl, lab = cv2.connectedComponents(sub[r0:r1].astype(np.uint8), connectivity=8)
        keep = np.unique(lab[(d[r0:r1] <= HALF) & sub[r0:r1]]); keep = keep[keep > 0]
        comp[r0:r1] = np.isin(lab, keep) & (d[r0:r1] <= CORR)
    has = comp.any(1); lo = np.argmax(comp, 1); hi = W - 1 - np.argmax(comp[:, ::-1], 1)
    comp = has[:, None] & (U >= lo[:, None]) & (U <= hi[:, None]) & (d <= CORR)
    exc = comp & (d > BAND); return vv, z, ds, d, comp, exc, cc, ppm
if __name__ != '__main__': pass
else:
  for l in open(logp, encoding='utf-8'):
    e = json.loads(l); r_ = picture(e)
    if r_ is None: continue
    vv, z, ds, d, comp, exc, cc, ppm = r_
    for i in range(len(vv)):
        w_ = 1.0 / max(z[i], 20.0) ** 2; q = int((e['odo'] + z[i]) // SC); inc = d[i] <= CORR
        xb = np.clip(((ds[i][inc] + CORR) / XC).astype(int), 0, NX - 1); lk = np.bincount(xb, minlength=NX) > 0
        xe = np.clip(((ds[i][exc[i]] + CORR) / XC).astype(int), 0, NX - 1); ex = np.bincount(xe, minlength=NX) > 0
        LOOK.setdefault(q, np.zeros((4, NX))); LOOK[q][0] += lk; LOOK[q][1] += ex
        if z[i] <= ZNEAR: LOOK[q][2] += lk; LOOK[q][3] += ex
  q0, q1 = min(LOOK), max(LOOK); L = np.zeros((q1 - q0 + 1, NX)); LW = np.zeros_like(L); E = np.zeros_like(L)
  for q in LOOK:
      a_ = LOOK[q]; nr = a_[2] >= 3                                                       # near looks (<= ZNEAR) replace far ones where there are >= 3
      L[q - q0] = np.where(nr, a_[2], a_[0]); E[q - q0] = np.where(nr, a_[3], a_[1])
  occ = (L >= 3) & (E * 2 >= L); xs = (np.arange(NX) + 0.5) * XC - CORR
  pieces = []
  for side in (-1, 1):
      msk = (occ & (np.sign(xs)[None, :] == side)).astype(np.uint8); nl, lab = cv2.connectedComponents(msk, connectivity=8)
      for k in range(1, nl):
          ii, jj = np.where(lab == k)
          if len(ii) < 20: continue
          ax = np.abs(xs[jj]); cols = np.unique(ii); outer = np.array([ax[ii == c_].max() for c_ in cols]); inner = np.array([ax[ii == c_].min() for c_ in cols])
          s = (q0 + cols + 0.5) * SC; length = s.max() - s.min(); area = len(ii) * SC * XC
          touch = inner.min() <= BAND + 0.3
          nA, nB = outer[: max(1, len(outer) // 5)].mean(), outer[-max(1, len(outer) // 5):].mean()
          t_end = 'low' if nA <= nB else 'high'; s_touch = s.min() if t_end == 'low' else s.max()
          sel = (outer >= 2.0) & (outer <= 3.8)
          slope = float(abs(np.polyfit(s[sel], outer[sel], 1)[0])) if sel.sum() >= 10 and np.ptp(s[sel]) >= 5 else None
          far = s[outer >= 3.8]; s_end = (far.min() if t_end == 'low' else far.max()) if len(far) else (s.max() if t_end == 'low' else s.min())
          slope_all = float(abs(np.polyfit(s, outer, 1)[0])) if len(s) >= 10 else None                          # whole-piece outer-edge slope (diagnostic only)
          sw = bool(touch and slope is not None and 0.06 <= slope <= 0.25 and length >= 8.0)
          pieces.append(dict(side=side, s0=round(float(s.min()), 1), s1=round(float(s.max()), 1), length=round(float(length), 1), area=round(float(area), 1),
                             touch=bool(touch), s_touch=round(float(s_touch), 1), s_end=round(float(s_end), 1), slope=None if slope is None else round(slope, 3), slope_all=None if slope_all is None else round(slope_all, 3),
                             outer_max=round(float(outer.max()), 2), switch=sw))
  np.savez_compressed(outp.replace('.json', '_grid.npz'), occ=occ, L=L, q0=q0, SC=SC, XC=XC, CORR=CORR)
  json.dump(dict(pk=pkn, km=round((q1 - q0) * SC / 1000, 3), pieces=pieces), open(outp, 'w', encoding='utf-8'), indent=1)
  print(pkn, len(pieces), 'pieces', sum(p_['switch'] for p_ in pieces), 'switch')
