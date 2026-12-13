"""Picture for osdar_switch.py: frames with the filled component, the surveyed switch span (rows of X -/+ L/2) and the detected ends of
(a) elbow, (b) jump, (c) bump; and width profiles with the per-range normal and the fitted bump.
python osdar_switch_draw.py <osdar23 dir> <seg dir> <res json> <out jpg> <seq/frame> [...]"""
import json, sys, os, numpy as np, cv2
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import osdar_switch as O
root, segd, resp, outp = sys.argv[1:5]; picks = sys.argv[5:]
R = {(r['seq'], r['frame']): r for r in json.load(open(resp, encoding='utf-8'))}
fig, ax = plt.subplots(2, len(picks), figsize=(5.2 * len(picks), 7.5), gridspec_kw=dict(height_ratios=[1.1, 1]))
for j, pk in enumerate(picks):
    seq, fn = pk.split('/'); T = json.load(open(os.path.join(root, seq, 'truth.json'), encoding='utf-8')); f = next(x for x in T['frames'] if x['frame'] == fn)
    r = R[(seq, fn)]; img = cv2.imread(os.path.join(root, seq, 'frames', fn)); m = cv2.imread(os.path.join(segd, seq, 'rail', fn[:-4] + '.png'), 0) > 127
    vv, z, cc, vh = O.geometry(T['T_cam'], T['K_out'], f); w, comp = O.width_profile(m, vv, z, cc, T['f_px'])
    ov = img.copy(); ov[vv[:, None].repeat(img.shape[1], 1)[comp], np.where(comp)[1]] = (0, 200, 255); img = cv2.addWeighted(img, 0.55, ov, 0.45, 0)
    for v_, c_ in zip(vv[::4], cc[::4]): cv2.circle(img, (int(c_), int(v_)), 1, (255, 255, 255), -1)
    rowof = lambda zz: int(round(vh + (z * (vv - vh)).mean() / zz)) if zz > 0 else 10 ** 6
    def hline(zz, col, lab, x0=0, x1=1280, th=2):
        y = rowof(zz)
        if vh < y < 720: cv2.line(img, (x0, y), (x1, y), col, th); cv2.putText(img, lab, (x0 + 4, y - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.7, col, 2)
    for s in r['sw']:
        hline(s['t0'], (0, 255, 0), 'truth start %.0f' % s['t0'], 0, 420, 3); hline(s['t1'], (0, 255, 0), 'truth end %.0f' % s['t1'], 0, 420, 3)
    if r['elbow']: hline(r['elbow']['near'], (255, 0, 255), 'a %.0f' % r['elbow']['near'], 430, 640); hline(r['elbow']['far'], (255, 0, 255), 'a %.0f' % r['elbow']['far'], 430, 640)
    for sp in r['jump']: hline(sp['near'], (255, 128, 0), 'b %.0f' % sp['near'], 650, 860); hline(sp['far'], (255, 128, 0), 'b %.0f' % sp['far'], 650, 860)
    if r['bump_flag']: hline(r['bump']['zp'], (0, 0, 255), 'c peak %.0f' % r['bump']['zp'], 870, 1280); hline(r['bump']['zs'], (0, 0, 255), 'c settle %.0f' % r['bump']['zs'], 870, 1280)
    ax[0, j].imshow(img[200:, :, ::-1]); ax[0, j].set_axis_off()
    sw = r['sw'][0] if r['sw'] else None
    ax[0, j].set_title('%s %s\n%s' % (seq.split('_')[0] + '_' + seq.split('_')[1], fn, 'switch X %.1f L %.1f lat %.1f' % (sw['X'], sw['L'], sw['lat']) if sw else 'no switch on our track'), fontsize=9)
    a = ax[1, j]; ok = np.isfinite(w) & (z <= 130); a.plot(z[ok], w[ok], '.', ms=3, color='0.3', label='filled width')
    med = np.array(r['med'], float); zb = O.Z0 + O.BIN * (np.arange(len(med)) + 0.5); a.step(zb, med, where='mid', color='tab:blue', label='normal (seq median)')
    if r['bump']:
        b = r['bump']; zz = np.linspace(20, 120, 400); x = b['d'] * (zz - b['zp']); h = np.clip(1 + x / b['lr'], 0, 1) * (x < 0) + np.exp(-np.maximum(x, 0) / b['tau']) * (x >= 0)
        kk = np.clip(((zz - O.Z0) // O.BIN).astype(int), 0, len(med) - 1)
        a.plot(zz, med[kk] + b['A'] * h, 'r-', lw=1.5, label='bump fit (%s)' % ('flag' if r['bump_flag'] else 'no flag'))
    for s in r['sw']: a.axvspan(s['t0'], s['t1'], color='g', alpha=0.15, label='truth span')
    a.axvline(r['zmin'], color='k', ls=':', label='bottom row'); a.set_xlim(0, 130); a.set_xlabel('range m'); a.set_ylabel('width m'); a.legend(fontsize=7)
fig.suptitle('OSDaR23 switches, per frame: green = surveyed span X-/+L/2; a elbow (magenta), b jump (orange), c bump peak/settle (red); orange fill = filled component', fontsize=10)
fig.tight_layout(); fig.savefig(outp, dpi=80); print('wrote', outp)
