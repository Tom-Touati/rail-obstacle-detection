"""Quick look: python eval/v26b_draw.py OUT.png pkg:frame [pkg:frame ...]   (pkg = ride | scenH ...)"""
import sys
from v26b_common import *
COL = [(255, 0, 255), (0, 165, 255), (255, 255, 0), (80, 80, 255), (0, 255, 255)]


def overlay(img, ax, blobs, rail, dim=0.75):
    t = (img * dim).astype(np.uint8)
    xs = np.arange(ax.W)[None, :]; half = np.maximum(ax.half, 0)[:, None] * P.F_PX / ax.Z[:, None]
    full = 0.5 * P.RAIL_BAND_W * P.F_PX / ax.Z[:, None]
    band = (np.abs(xs - ax.u[:, None]) <= half) & ax.judged[:, None]
    out = (np.abs(np.abs(xs - ax.u[:, None]) - full) <= 1.2) & (ax.Z[:, None] < 200)
    seen = band & (rail >= 128)
    t[seen] = (0.6 * t[seen] + 0.4 * np.array([60, 200, 60])).astype(np.uint8)
    miss = band & ~seen; t[miss] = (0.6 * t[miss] + 0.4 * np.array([200, 120, 0])).astype(np.uint8)
    t[out] = (255, 255, 255)
    n = 0
    for b in blobs:
        c = (150, 150, 150) if b['kind'] == 'mask ends' else ((0, 200, 255) if b['kind'] != 'blob' else COL[n % len(COL)])
        n += b['kind'] == 'blob'
        for r, (a, e) in b['reg'].items():
            k = P.F_PX / ax.Z[r]; a_, e_ = int(ax.u[r] + (B.LAT[a] - .025) * k), int(ax.u[r] + (B.LAT[e] + .025) * k) + 1
            t[r, max(0, a_):e_] = (0.3 * t[r, max(0, a_):e_] + 0.7 * np.array(c)).astype(np.uint8)
    return t


if __name__ == '__main__':
    tiles = []
    for a in sys.argv[2:]:
        p, i = a.split(':'); i = int(i)
        pk = Package(PK + ('/ride' if p == 'ride' else '/synth/' + p))
        r = list(pk.run(i, i))[-1]; img = pk.image(i)
        t = overlay(img, r['ax'], r['blobs'], r['rail'])[290:720, 300:1060]
        o = img[290:720, 300:1060]
        bar = np.zeros((86, 1520, 3), np.uint8)
        cv2.putText(bar, f"{a}  judged to {r['ax'].z_judge:.0f} m, mask to {r['info']['reach']:.0f}, usual {r['info']['usual'] or 0:.0f}, far curve {r['ax'].d1:.5f}", (6, 18), 0, .55, (255, 255, 255), 1, cv2.LINE_AA)
        for n, b in enumerate(r['blobs'][:4]):
            cv2.putText(bar, f"{b['kind']}: foot {b['z_foot']:.0f} to {b['z_end']:.0f} m lat {b['lat']:+.2f} w {b['w_m']:.2f} h {b['h_m']:.2f}{'+' if b['open_top'] else ''} area {b['area_m2']:.2f} share {b['share']:.2f} depth {b['depth']:.2f} body {b['body']} cut {b['foot_cut']}", (6, 34 + 15 * n), 0, .45, (200, 255, 200), 1, cv2.LINE_AA)
        tiles.append(np.vstack([np.hstack([o, t]), bar]))
    cv2.imwrite(sys.argv[1], np.vstack(tiles))
