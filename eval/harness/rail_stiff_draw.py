"""python rail_stiff_draw.py OUT.jpg H_DIR PKG:odo[:title] ... : per panel the picture nearest that odometer with our stiff pair (green / cyan),
every stiff line (grey), every stiff pair (blue = parallel, magenta = converging = switch, with its centre line), the per-picture switch
START / END (red / orange across our track), the spans accumulated so far (thick ticks right of our track) and the labels (white ticks)."""
import json, os, sys
import cv2
import numpy as np
import rail_stiff as S
R, F = S.R, S.F
LAB = json.load(open(os.environ.get('LABELS', 'r_rail_labels.json'), encoding='utf-8'))


def panel(pkn, odo_t, title, hd):
    pk, g, L = R.packs(pkn); H = json.load(open(os.path.join(hd, 'h_%s.json' % pkn), encoding='utf-8'))['H'] if hd else []
    for e in sorted(L, key=lambda e: abs(e['odo'] - odo_t)):                                 # the nearest picture whose strip could be built
        k = e['k']; f = pk['frames'][k]
        F.G_HIST.clear(); F.G_HIST.extend(h['reach']['G'] for h in H if h['k'] < k and h.get('reach'))
        im = cv2.imread(f['img'], 0); m = cv2.imread(F.mask_path(pkn, f), 0)
        if m.shape != im.shape: m = cv2.resize(m, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST)
        SS = S.StiffSpans(g); SS.update(im.astype(np.float32), e['vh'], e['prof'], e['odo'], m)
        if SS.fr is not None and SS.fr[0].ok: break
    fr, i0, mx, my = SS.fr
    vis = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR); mm = m > 127; vis[mm] = (0.6 * vis[mm] + [0, 50, 0]).astype(np.uint8)
    def uv(i, x):
        i = int(np.clip(round(i), 0, len(mx) - 1)); c = int(np.clip(round((x + R.HALF) / R.DX - 0.5), 0, R.NX - 1)); return int(mx[i, c]), int(my[i, c])
    def poly(ii, xx, col, t=1):
        for a in range(len(ii) - 1):
            if ii[a + 1] - ii[a] <= 8: cv2.line(vis, uv(ii[a], xx[a]), uv(ii[a + 1], xx[a + 1]), col, t, cv2.LINE_AA)
    s0 = i0 * R.DS
    if fr.ok:
        for ii, xs in fr.lines: poly(ii, xs, (140, 140, 140))
        for p in fr.pairs:
            col = {'parallel': (255, 120, 0), 'switch': (255, 0, 255), 'ours': (0, 200, 200)}.get(p['kind'], (255, 120, 0))
            for ii, xx in (p['a'], p['b']): poly(ii, xx, col, 2)
            if p['kind'] == 'switch':
                for key, c2 in (('zt', (0, 0, 255)), ('ze', (0, 140, 255))):
                    i = p[key] / R.DS
                    if 0 <= i < fr.n: cv2.line(vis, uv(i, fr.xl[int(i)] - 1), uv(i, fr.xr[int(i)] + 1), c2, 2)
        rr = np.arange(fr.n); poly(rr, fr.xl, (0, 255, 0), 1); poly(rr, fr.xr, (255, 255, 0), 1)
        Hk = [h for h in H if h['k'] <= k]
        for q in (Hk[-1]['spans'] if Hk else []):
            for key, col, txt in ((q['points'], (0, 0, 255), 'START'), ('s1' if q['points'] == 's0' else 's0', (0, 140, 255), 'END')):
                i = (q[key] - s0) / R.DS
                if 0 <= i < fr.n: a = uv(i, fr.xr[int(i)] + 1.0); b = uv(i, fr.xr[int(i)] + 2.5); cv2.line(vis, a, b, col, 5); cv2.putText(vis, '%s %.0f' % (txt, q[key]), (b[0] + 4, b[1] + 4), 0, 0.5, col, 1)
        for sw in LAB.get(pkn, {}).get('switches', []):
            for key in ('s0', 's1'):
                i = (sw[key] - s0) / R.DS
                if 0 <= i < fr.n: a = uv(i, fr.xl[int(i)] - 3); b = uv(i, fr.xl[int(i)] - 1.5); cv2.line(vis, a, b, (255, 255, 255), 3); cv2.putText(vis, 'label %s %d' % (key, sw[key]), (a[0] - 130, a[1] + 4), 0, 0.5, (255, 255, 255), 1)
        for z in (50, 100, 150, 200):
            i = (e['odo'] + z - s0) / R.DS
            if 0 <= i < fr.n: cv2.putText(vis, '%dm' % z, uv(i, fr.xr[int(i)] + 5.0), 0, 0.45, (0, 200, 255), 1)
    v0 = int(max(0, e['vh'] - 10)); vis = vis[v0:]
    cv2.putText(vis, '%s k%d odo %.0f  pair followed to %.0f m  pairs %d  %s' % (pkn, k, e['odo'], (fr.reach * R.DS + s0 - e['odo']) if fr.ok else 0, len(fr.pairs) if fr.ok else 0, title), (8, 20), 0, 0.6, (255, 255, 255), 2)
    return cv2.resize(vis, (960, int(vis.shape[0] * 960 / vis.shape[1])))


if __name__ == '__main__':
    hd = sys.argv[2] if sys.argv[2] != '-' else None; P = []
    for a in sys.argv[3:]:
        p = a.split(':'); P.append(panel(p[0], float(p[1]), p[2] if len(p) > 2 else '', hd))
    h = max(x.shape[0] for x in P); P = [np.vstack([x, np.zeros((h - x.shape[0], 960, 3), np.uint8)]) for x in P]
    if len(P) % 2: P.append(np.zeros_like(P[0]))
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(P[i:i + 2]) for i in range(0, len(P), 2)]), [cv2.IMWRITE_JPEG_QUALITY, 82])
