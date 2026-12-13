"""Pictures of rail_follow: python rail_follow_draw.py OUT.jpg PKG:k[:label] ...  (label text optional; spans of h_<pkg>.json in H_DIR if set)
Per panel: the picture's lower part (rows from the horizon down), our followed rails from the bottom up (green / cyan, thin where coasting),
other followed lines (magenta = branch from / merge into ours, grey = free), the split / merge points (yellow), per-picture span ends (red = tips,
orange = clear), the labelled ends (white ticks) and the range grid."""
import json, os, sys
import cv2
import numpy as np
import rail_follow as F
import rails39 as R

LAB = json.load(open(os.environ.get('LABELS', 'r_rail_labels.json'), encoding='utf-8'))


def panel(pkn, k, title=''):
    pk, g, L = R.packs(pkn); e = [x for x in L if x['k'] == k][0]; f = pk['frames'][k]
    im = cv2.imread(f['img'], 0); m = cv2.imread(F.mask_path(pkn, f), 0)
    if m.shape != im.shape: m = cv2.resize(m, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST)
    hd = os.environ.get('H_DIR'); F.G_HIST.clear()
    if hd and os.path.exists(os.path.join(hd, 'h_%s.json' % pkn)):                              # replay the recording's gauge history up to this picture (causal)
        F.G_HIST.extend(h['reach']['G'] for h in json.load(open(os.path.join(hd, 'h_%s.json' % pkn), encoding='utf-8'))['H'] if h['k'] < k and h.get('reach') and 'G' in h['reach'])
    S = F.FollowSpans(g); sp = S.update(im.astype(np.float32), e['vh'], e['prof'], e['odo'], m)
    s0, W, Wm, Ls, xl, xr, ev, sp, gs = S.last; st = F.strip_of(im.astype(np.float32), e['vh'], e['prof'], e['odo'], g); mx, my = st[2], st[3]
    vis = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR); ov = vis.copy(); ov[m > 127] = (0.5 * ov[m > 127] + [0, 60, 0]).astype(np.uint8); vis = ov
    def uv(i, x):
        i = int(np.clip(round(i), 0, len(mx) - 1)); c = int(np.clip(round((x + R.HALF) / R.DX - 0.5), 0, R.NX - 1)); return int(mx[i, c]), int(my[i, c])
    n = len(W); reach = F.follow.reach
    for xs, col, kk in ((xl, (0, 255, 0), 0), (xr, (255, 255, 0), 1)):
        last = reach[2 + kk]
        for i in range(n - 1):
            cv2.line(vis, uv(i, xs[i]), uv(i + 1, xs[i + 1]), col, 1, cv2.LINE_AA)
    for ii, xx, sg, conn in Ls:
        col = (255, 0, 255) if conn else (150, 150, 150)
        for a in range(len(ii) - 1): cv2.line(vis, uv(ii[a], xx[a]), uv(ii[a + 1], xx[a + 1]), col, 1, cv2.LINE_AA)
        if conn: cv2.circle(vis, uv(ii[0], xx[0]), 4, (0, 255, 255), 1)
    for q in sp:
        for key, col in ((q['points'], (0, 0, 255)), ('s1' if q['points'] == 's0' else 's0', (0, 140, 255))):
            i = (q[key] - s0) / R.DS
            if 0 <= i < n: a = uv(i, xl[int(i)] - 1.5); b = uv(i, xr[int(i)] + 1.5); cv2.line(vis, a, b, col, 2)
    for sw in LAB.get(pkn, {}).get('switches', []):
        for key in ('s0', 's1'):
            i = (sw[key] - s0) / R.DS
            if 0 <= i < n: a = uv(i, xl[int(i)] - 3); b = uv(i, xl[int(i)] - 2); cv2.line(vis, a, b, (255, 255, 255), 3); cv2.putText(vis, '%s %d' % (key, sw[key]), (a[0] - 90, a[1] + 4), 0, 0.45, (255, 255, 255), 1)
    hd = os.environ.get('H_DIR')                                                             # spans accumulated through the video up to this picture
    if hd and os.path.exists(os.path.join(hd, 'h_%s.json' % pkn)):
        Hk = [h for h in json.load(open(os.path.join(hd, 'h_%s.json' % pkn), encoding='utf-8'))['H'] if h['k'] <= k]
        for q in (Hk[-1]['spans'] if Hk else []):
            for key, col, txt in ((q['points'], (0, 0, 255), 'START (tips)'), ('s1' if q['points'] == 's0' else 's0', (0, 140, 255), 'END (clear)')):
                i = (q[key] - s0) / R.DS
                if 0 <= i < n: a = uv(i, xr[int(i)] + 1.0); b = uv(i, xr[int(i)] + 2.5); cv2.line(vis, a, b, col, 4); cv2.putText(vis, '%s %.0f' % (txt, q[key]), (b[0] + 4, b[1] + 4), 0, 0.45, col, 1)
    for z in (40, 60, 80, 100, 150, 200):
        i = (e['odo'] + z - s0) / R.DS
        if 0 <= i < n: p = uv(i, xr[int(i)] + 4.0); cv2.putText(vis, '%dm' % z, p, 0, 0.4, (0, 200, 255), 1)
    v0 = int(max(0, e['vh'] - 10)); vis = vis[v0:]
    cv2.putText(vis, '%s k%d odo %.0f  rails followed to %.0f/%.0f m  gauge x%.2f  %s' % (pkn, k, e['odo'], reach[0] * R.DS + s0 - e['odo'], reach[1] * R.DS + s0 - e['odo'], gs, title), (8, 18), 0, 0.5, (255, 255, 255), 1)
    return vis


if __name__ == '__main__':
    P = []
    for a in sys.argv[2:]:
        p = a.split(':'); P.append(panel(p[0], int(p[1]), p[2] if len(p) > 2 else ''))
    w = 1280; P = [cv2.resize(x, (w, int(x.shape[0] * w / x.shape[1]))) for x in P]
    cv2.imwrite(sys.argv[1], np.vstack(P), [cv2.IMWRITE_JPEG_QUALITY, 85])
