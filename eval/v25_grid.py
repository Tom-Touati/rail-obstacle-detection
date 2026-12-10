"""One image grid of the FAR set: rows = examples by distance, columns = methods. Examples by rule, from CHECK only:
per range bin the person window whose SINGLE-CROP score is the median of the bin; plus the median-score person among those the winner
misses (if no row shows a miss); plus the clear window of median score among those above the winner's threshold.
    python eval/v25_grid.py far_set.pkl maps_dir scores.json out.jpg|png <a> <b> <merge method> <winner>"""
import json, os, pickle, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v25_far_gpu as G  # noqa: E402
import v25_far_score as S  # noqa: E402

TW, TH, CAP = 400, 300, 58
NAMES = {'a': 'One frame, whole image (v16)', 'b': 'One frame, x4 crop'}


def where(w, i, m, D, info):
    """image to show, person probability map to outline, place of the maximum (foot, crop px)"""
    g = S.gate(w['Z']); hp = S.HK / w['Z']; ld = lambda n: np.load(os.path.join(D, n.replace(':', '_') + '.npy'), mmap_mode='r'); k = m.split(':')[0]
    if k in 'ab':
        x = ld('whole' if k == 'a' else 'crop')[i, 0, 0].astype(np.float32); im = G.up(w['frames'][0], w['M']['klt'][0], cv2.INTER_NEAREST if k == 'a' else cv2.INTER_LINEAR); ev = S.boxmean(x, hp)
    elif k in 'ef':
        B = S.aligned(w, ld('crop')[i], 0, int(m.split(':')[1])); im = G.merged(w, 'c:klt:5', 0); x = None; ev = B.mean(0) if k == 'e' else info(B).sum(0)
    elif k == 'g':
        X = ld(m[2:]); B = S.aligned(w, X[i], 0, X.shape[1]); im = G.merged(w, m[2:], 0); x = None; ev = info(B).sum(0)
    else:
        x = ld(m)[i, 0, 0].astype(np.float32); im = G.merged(w, m, 0); ev = S.boxmean(x, hp)
    s = ev[g]; y, u = np.unravel_index(s.argmax(), s.shape)
    return im, x, (u + g[1].start, y + g[0].start)


def main():
    W = pickle.load(open(sys.argv[1], 'rb')); D = sys.argv[2]; sc = json.load(open(sys.argv[3])); cols = sys.argv[5:9]; sp, kd, bn = [np.array([w[x] for w in W]) for x in ('split', 'kind', 'bin')]
    val = {m: np.array(sc[m + '|0']) for m in cols}; thr = {m: np.quantile(v[(sp == 'check') & (kd == 'clear')], .95, method='higher') for m, v in val.items()}; win = cols[3]; med = lambda ix, v: ix[np.argsort(v[ix])[len(ix) // 2]]
    rows = [med(np.where((sp == 'check') & (kd == 'person') & (bn == b))[0], val['b']) for b in range(5)]
    if all(val[win][i] > thr[win] for i in rows):
        c = np.where((sp == 'check') & (kd == 'person') & (val[win] <= thr[win]))[0]; rows += [med(c, val[win])] if len(c) else []
    c = np.where((sp == 'check') & (kd == 'clear') & (val[win] > thr[win]))[0]; rows.append(med(c, val[win])); rows.sort(key=lambda i: W[i]['Z']); llr = None
    if win[0] in 'fg':
        llr = S.LLR(); inf = S.build(W, D, win, 0)[1]; llr.e, llr.v = np.array(inf['edges']), np.array(inf['llr'])
    txt = lambda im, t, x, y, c=(255, 255, 255), f=.62: cv2.putText(im, t, (x, y), cv2.FONT_HERSHEY_SIMPLEX, f, c, 2 if f > .6 else 1, cv2.LINE_AA); out = []
    head = np.zeros((44, TW * 4, 3), np.uint8)
    for k, m in enumerate(cols):
        txt(head, NAMES.get(m, sys.argv[9 + k - 2] if len(sys.argv) > 9 + k - 2 else m), TW * k + 8, 29, f=.66)
    out.append(head)
    for i in rows:
        w = W[i]; hp = S.HK / w['Z']; h = max(34.0, 1.9 * hp); wd = h * TW / TH; clear = w['kind'] == 'clear'; line = []; tr = w.get('true', np.array([48., 70.])); cy = 70 - .45 * hp
        for m in cols:
            im, x, pk = where(w, i, m, D, llr); z = TH / (h * 4); A = np.array([[z, 0, TW / 2 - z * 4 * 48], [0, z, TH / 2 - z * 4 * cy]]); t = cv2.warpAffine(np.clip(im, 0, 255).astype(np.uint8), A, (TW, TH), flags=cv2.INTER_NEAREST if m == 'a' else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); q = lambda a, b: (int(A[0, 0] * 4 * (a + .5) + A[0, 2]), int(A[1, 1] * 4 * (b + .5) + A[1, 2]))
            if x is not None:
                mm = cv2.warpAffine(cv2.resize(x, (384, 384), interpolation=cv2.INTER_LINEAR), A, (TW, TH)); cs, _ = cv2.findContours((mm >= .5).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(t, cs, -1, (255, 0, 255), 2)
            hit = val[m][i] > thr[m]
            if not clear:
                cv2.rectangle(t, q(tr[0] - .25 * hp, tr[1] - hp), q(tr[0] + .25 * hp, tr[1]), (80, 255, 80), 2)
            if hit:
                cv2.rectangle(t, q(pk[0] - .25 * hp - 1, pk[1] - .95 * hp - 1), q(pk[0] + .25 * hp + 1, pk[1] + 1), (0, 220, 255), 2)
            bar = np.zeros((CAP, TW, 3), np.uint8); bar[:] = (30, 30, 150) if hit == clear else (30, 110, 30); kind = 'clear track' if clear else ('pasted person' if w['src'] == 'paste' else 'real person (shrunk)'); txt(bar, f"{w['Z']:.0f} m, {hp:.0f} px, {kind}", 8, 23, f=.62)
            txt(bar, ('FALSE ALARM' if hit else 'correctly quiet') + f'  score {val[m][i]:.2f}' if clear else ('FOUND' if hit else 'MISSED') + f'  score {val[m][i]:.2f} (needs {thr[m]:.2f})', 8, 48, f=.62); line.append(cv2.copyMakeBorder(np.vstack([t, bar]), 0, 4, 0, 4, cv2.BORDER_CONSTANT)[:, :TW])
        out.append(np.hstack(line))
    leg = np.zeros((34, TW * 4, 3), np.uint8); txt(leg, 'green box = true place   yellow box = where the method sees the person   pink line = model says person (one image)   5 % false alarms on clear track', 8, 23, f=.55); out.append(leg); img = np.vstack(out)
    cv2.imwrite(sys.argv[4], img, [cv2.IMWRITE_PNG_COMPRESSION, 9]); n = 256
    while os.path.getsize(sys.argv[4]) > 2e6 and n > 24:                       # palette PNG until it is under 2 MB
        from PIL import Image
        n = n // 2 if n < 256 else 256; Image.fromarray(img[:, :, ::-1]).quantize(n, dither=Image.Dither.NONE).save(sys.argv[4], optimize=True); n -= 1
    print('rows', [(W[i]['name'], W[i]['kind'], round(W[i]['Z'])) for i in rows], img.shape, os.path.getsize(sys.argv[4]))


if __name__ == '__main__':
    main()
