"""v25 step 1: alignment error of past frames on label-free ride background (NO detection score, no segmenter).
60 random windows (current frame t, range Z log-uniform 200-700 m, speed > 2 m/s, hazards +-30 m skipped), ages 1-8 frames.
Features are split in 40 px checkerboard tiles: half A estimates, half B judges.
 error2d   = |where the method puts the past position of the object's foot point - where the B-half rotation puts it| (source px)
 perp      = median |residual of the B features across the expansion direction| under the method's rotation (image methods only)
 contrast  = gradient kept by thin near-vertical held-out structure at about the object's range after averaging N frames
    python eval/v25_align_error.py --ride <package with frames, ins.csv, frames.csv, eval/labels> --seg <seg_m2f> --out <json>
"""
import argparse, csv, json, math, os, sys, time
import cv2
import numpy as np
from PIL import Image
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution_v25'))
import params as P  # noqa: E402
import align25 as A25  # noqa: E402
from camera import FrameView  # noqa: E402
from tracking import Ego  # noqa: E402

CW, CH, FX, FY, SC = 96, 96, 48, 70, 4


def old_crop(img, s, foot):
    M = np.array([[s * SC, 0, SC * (FX - s * foot[0])], [0, s * SC, SC * (FY - s * foot[1])]], np.float32)
    return cv2.warpAffine(img, M, (CW * SC, CH * SC), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ride', required=True); ap.add_argument('--seg', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--n', type=int, default=60); ap.add_argument('--seed', type=int, default=25); ap.add_argument('--ages', type=int, default=8)
    a = ap.parse_args()
    rng = np.random.RandomState(a.seed)
    ins = list(csv.DictReader(open(os.path.join(a.ride, 'ins.csv'))))
    frames = list(csv.DictReader(open(os.path.join(a.ride, 'frames.csv'))))
    haz = [o['s_label_m'] for o in json.load(open(os.path.join(PKG, 'eval', 'labels', 'objects.json'), encoding='utf-8'))['objects'] if o.get('hazard')]
    ego = Ego(); ii = 0; st = []
    yaw_t, yaw = [], []
    for fi, fr in enumerate(frames):
        t = int(fr['time_ms'])
        while ii < len(ins) and int(ins[ii]['time_ms']) <= t:
            ego.add({k: (v if k == 'fix_quality' else float(v)) for k, v in ins[ii].items()})
            yaw_t.append(int(ins[ii]['time_ms'])); yaw.append(float(ins[ii]['heading_deg'])); ii += 1
        te = t - P.FRAME_LATENCY_MS
        pit = ego.pitch_at(te)
        st.append(dict(t=t, odo=ego.odo_at(te), v=ego.speed(), vh=P.V_H + P.PITCH_ROW_A + P.PITCH_ROW_B * pit,
                       yaw=float(np.interp(te, yaw_t, np.unwrap(np.radians(yaw)))), stem=f"{int(fr.get('index', fi)):04d}_{t}"))
    cache = {}

    def load(i):
        if i not in cache:
            im = cv2.imread(os.path.join(a.ride, 'frames', st[i]['stem'] + '.jpg'))
            lab = np.array(Image.open(os.path.join(a.seg, 'labels', st[i]['stem'] + '.png'))); rail = np.array(Image.open(os.path.join(a.seg, 'rail', st[i]['stem'] + '.png')))
            cache[i] = (im, cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), FrameView(lab, rail, st[i]['vh']))
            if len(cache) > 12:
                cache.pop(next(iter(cache)))
        return cache[i]
    wins = []
    while len(wins) < a.n:
        i = rng.randint(a.ages, len(st)); Z = math.exp(rng.uniform(math.log(200), math.log(700)))
        if st[i]['v'] < 2 or any(abs(Z - (s - st[i]['odo'])) < 30 for s in haz):
            continue
        wins.append((i, Z))
    rows, contrast, tm = [], [], []
    for wi, (i, Z) in enumerate(wins):
        im, g, view = load(i)
        pts = A25.detect(g)
        tile = ((pts[:, 0] // 40 + pts[:, 1] // 40) % 2).astype(bool)
        v0 = view.row_of(Z); u0 = view.centre_at(v0)[0]; p0 = np.array([u0, v0])
        warps = {k: [im.astype(np.float32)] for k in ('old', 'old_pc', 'klt')}
        ref = cv2.cvtColor(old_crop(im, 1.0, (u0, v0)), cv2.COLOR_BGR2GRAY).astype(np.float32)
        chain, pj, gp = None, None, g
        for age in range(1, a.ages + 1):
            j = i - age
            imj, gj, vj_ = load(j)
            d = st[i]['odo'] - st[j]['odo']; s = (Z + d) / Z; Zj = Z + d
            dpsi = st[i]['yaw'] - st[j]['yaw']; e = A25.foe(dpsi)
            t0 = time.perf_counter()
            p_all, q_all = A25.track(g, gj, pts)
            key = {tuple(p): b for p, b in zip(pts, tile)}
            hb = np.array([key[tuple(p)] for p in p_all], bool)
            tm.append(time.perf_counter() - t0)
            ra = A25.rotation(p_all[~hb], q_all[~hb], e); rb = A25.rotation(p_all[hb], q_all[hb], e); rall = A25.rotation(p_all, q_all, e)
            row = dict(win=wi, frame=i, Z=round(Z, 1), age=age, d=round(d, 2), dpsi_deg=round(math.degrees(dpsi), 3), n=len(p_all))
            if ra is None or rb is None or rall is None:
                rows.append(dict(row, fail=1)); continue
            # chained: consecutive pairs only (one registration per new frame), composed; half A corners of each newer frame
            jn = j + 1; gn = load(jn)[1]
            pn = A25.detect(gn); pn = pn[((pn[:, 0] // 40 + pn[:, 1] // 40) % 2) == 0]
            pp, qq = A25.track(gn, gj, pn); rc = A25.rotation(pp, qq, A25.foe(st[jn]['yaw'] - st[j]['yaw']))
            chain = None if rc is None or (age > 1 and chain is None) else (rc[0] if age == 1 else A25.compose(chain, rc[0]))
            q_of = lambda sol: (A25.invert(A25.plane_matrix(sol, s, e)) @ np.array([p0[0], p0[1], 1.0]))
            qB = q_of(rb[0])
            # old v24 geometry: INS pitch row, mask-centre column
            vj = vj_.v_h + P.F_FOOT / Zj; uj = vj_.centre_at(vj)[0]
            q_old = np.array([uj, vj])
            w = cv2.cvtColor(old_crop(imj, s, q_old), cv2.COLOR_BGR2GRAY).astype(np.float32)
            (dx, dy), resp = cv2.phaseCorrelate(ref, w, cv2.createHanningWindow(w.shape[::-1], cv2.CV_32F))
            ok = abs(dx) <= 2 * SC and abs(dy) <= 2 * SC and resp > 0.05
            q_pc = q_old + (np.array([dx, dy]) / SC / s if ok else 0)
            q_pcfree = q_old + np.array([dx, dy]) / SC / s
            # static camera (no correction at all)
            q_stat = e + (p0 - e) / s
            # ECC (translation + roll) on the strip around the horizon, half A tiles only, starting from no motion; no parallax model
            ys0, ys1 = int(P.V_H - 120), int(P.V_H + 30); mk = ((np.add.outer(np.arange(ys0, ys1) // 40, np.arange(1280) // 40)) % 2 == 0).astype(np.uint8)
            try:
                _, Me = cv2.findTransformECC(g[ys0:ys1], gj[ys0:ys1], np.eye(2, 3, dtype=np.float32), cv2.MOTION_EUCLIDEAN, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 1e-5), mk, 5)
                pi = e + (p0 - e) / s                                           # where the plane point sits before the expansion
                q_ecc = Me @ np.array([pi[0], pi[1] - ys0, 1.0]) + np.array([0, ys0])
            except cv2.error:
                q_ecc = q_stat
            # KLT (A) followed by NCC on a background ring at the object (object box masked), search +-12 px, sub-pixel peak
            Mk = A25.plane_matrix(ra[0], s, e); wk = cv2.cvtColor(cv2.warpAffine(imj, Mk, (1280, 720), borderMode=cv2.BORDER_REPLICATE), cv2.COLOR_BGR2GRAY)
            hp = P.F_PX * 1.7 / Z; R = int(max(40, 1.5 * hp)); ui, vi = int(round(u0)), int(round(v0 - hp / 2))
            ui = min(max(ui, R + 13), 1279 - R - 13); tpl = g[vi - R:vi + R + 1, ui - R:ui + R + 1].astype(np.float32); src = wk[vi - R - 12:vi + R + 13, ui - R - 12:ui + R + 13].astype(np.float32)
            mm = np.ones_like(tpl); mm[int(R - 0.7 * hp):int(R + 0.7 * hp), int(R - 0.4 * hp):int(R + 0.4 * hp)] = 0
            cc = cv2.matchTemplate(src, tpl, cv2.TM_CCORR_NORMED if False else cv2.TM_CCOEFF_NORMED, mask=mm); _, pk, _, (px, py) = cv2.minMaxLoc(cc)
            sub = lambda l, m_, r_: 0.0 if (l - 2 * m_ + r_) == 0 else 0.5 * (l - r_) / (l - 2 * m_ + r_)
            fx_ = px + (sub(cc[py, px - 1], cc[py, px], cc[py, px + 1]) if 0 < px < 24 else 0) - 12; fy_ = py + (sub(cc[py - 1, px], cc[py, px], cc[py + 1, px]) if 0 < py < 24 else 0) - 12
            q_ncc = q_of(ra[0]) + np.array([fx_, fy_]) / s
            # perp residual of B under A's rotation
            AA, bb, L = A25._system(p_all[hb], q_all[hb], e); r = AA @ ra[0] - bb
            good = np.abs(r) < 3
            row.update(fail=0, rot=[round(float(x), 3) for x in (rall[0][0], rall[0][1], math.degrees(rall[0][2]))], inl=int(rall[2].sum()),
                       e_static=(q_stat - qB).round(3).tolist(), e_old=(q_old - qB).round(3).tolist(), e_pc=(q_pc - qB).round(3).tolist(), pc_used=bool(ok),
                       e_pcfree=(q_pcfree - qB).round(3).tolist(), e_kltA=(q_of(ra[0]) - qB).round(3).tolist(), e_all=(q_of(rall[0]) - qB).round(3).tolist(), e_ecc=(q_ecc - qB).round(3).tolist(), e_kltncc=(q_ncc - qB).round(3).tolist(),
                       e_chain=None if chain is None else (q_of(chain) - qB).round(3).tolist(),
                       perp_med=round(float(np.median(np.abs(r[good & (L > 15)]))), 3))
            rows.append(row)
            Ms = np.array([[s, 0, p0[0] - s * q_old[0]], [0, s, p0[1] - s * q_old[1]]]); Mp = np.array([[s, 0, p0[0] - s * q_pc[0]], [0, s, p0[1] - s * q_pc[1]]])
            for k, M in (('old', Ms), ('old_pc', Mp), ('klt', A25.plane_matrix(ra[0], s, e))):
                warps[k].append(cv2.warpAffine(imj.astype(np.float32), M, (1280, 720), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
        # thin structure: strongest horizontal-gradient columns in a band around the object, held-out tiles only
        y0, y1 = int(v0 - 60), int(v0 + 10); x0, x1 = int(max(5, u0 - 160)), int(min(1275, u0 + 160))
        def grad(x):
            gg = cv2.cvtColor(np.clip(x, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
            gg = cv2.blur(gg, (1, 9))                                           # along the structure: noise down, the edge stays
            return np.abs(cv2.Sobel(gg, cv2.CV_32F, 1, 0, ksize=3))
        g1 = grad(warps['klt'][0])
        yy, xx = np.mgrid[y0:y1, x0:x1]; hold = ((xx // 40 + yy // 40) % 2 == 1)
        G = np.where(hold, g1[y0:y1, x0:x1], 0); sel = G >= np.percentile(G[hold], 98)
        c = dict(win=wi)
        for N in (3, 5, 9):
            for k in warps:
                if len(warps[k]) >= N:
                    c[f'{k}_{N}'] = round(float(cv2.dilate(grad(np.mean(warps[k][:N], 0)), np.ones((1, 3)))[y0:y1, x0:x1][sel].mean() / G[sel].mean()), 3)
        contrast.append(c)
        if wi % 10 == 0:
            print(wi, flush=True)
    json.dump(dict(rows=rows, contrast=contrast), open(a.out, 'w'))
    R = [r for r in rows if not r['fail']]
    print('pairs', len(rows), 'failed fits', len(rows) - len(R), 'KLT ms/pair', round(1000 * float(np.median(tm)), 1))
    for ages in ((1, 2), (3, 4), (5, 8), (1, 8)):
        S = [r for r in R if ages[0] <= r['age'] <= ages[1]]
        print(f'ages {ages} n={len(S)}')
        for k in ('e_static', 'e_old', 'e_pc', 'e_pcfree', 'e_ecc', 'e_kltncc', 'e_kltA', 'e_chain'):
            E = np.array([r[k] for r in S if r[k] is not None]); n = np.linalg.norm(E, axis=1)
            print(f'  {k:9s} |err| median {np.median(n):.2f} p90 {np.percentile(n, 90):.2f}   sd x {1.4826 * np.median(np.abs(E[:, 0] - np.median(E[:, 0]))):.2f} y {1.4826 * np.median(np.abs(E[:, 1] - np.median(E[:, 1]))):.2f}  bias {np.median(E, 0).round(2)}')
        print('  perp B-under-A median', round(float(np.median([r['perp_med'] for r in S])), 3), ' pc accepted', round(np.mean([r['pc_used'] for r in S]), 2))
    for k in ('old_3', 'old_5', 'old_9', 'old_pc_5', 'klt_3', 'klt_5', 'klt_9'):
        x = [c[k] for c in contrast if k in c]
        print('contrast kept', k, round(float(np.median(x)), 3), 'p10', round(float(np.percentile(x, 10)), 3))


if __name__ == '__main__':
    main()
