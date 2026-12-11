"""runs/night/n20_grid.png: python grid.py DIR runs.json out.png. runs.json: {"methods": [[label, key], ...], "levels": {...}} and scores_<set>.npz from final.py (one array per method)."""
import io, json, pickle, sys
import cv2
import numpy as np
import common as C
from sheet import view
W, T, NC = 1600, 150, 5
GREEN, RED, GREY, INK = (70, 150, 30), (40, 40, 205), (110, 110, 110), (30, 30, 30)


def text(im, s, x, y, sc=.5, c=INK, b=1):
    cv2.putText(im, s, (int(x), int(y)), cv2.FONT_HERSHEY_SIMPLEX, sc, c, b, cv2.LINE_AA)


def band(s, h=34, sub=''):
    im = np.full((h + (22 if sub else 0), W, 3), 245, np.uint8); text(im, s, 10, 24, .68, INK, 2); text(im, sub, 10, 46, .48, GREY) if sub else None; return im


def cell(s, sc, J, person, w=W // NC):
    im = np.full((T + 10, w, 3), 255, np.uint8); p = cv2.warpAffine(s['frames'][0], s['M'][0][:2], (96, 96), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); im[5:5 + T, 5:5 + T] = view(p, C.HK / s['Z'], (), T); x = T + 14
    text(im, f"{s['Z']:.0f} m, {C.HK / s['Z']:.0f} px", x, 24, .5, INK, 1)
    for k, (lab, key) in enumerate(J['methods']):
        f = sc[key] > J['levels'][key]; good = f == person; text(im, lab, x, 48 + 36 * k, .45, GREY); text(im, ('found' if f else 'missed') if person else ('FALSE ALARM' if f else 'quiet'), x, 64 + 36 * k, .5, GREEN if good else RED, 2)
    return im


def row(cells):
    cells = cells + [np.full((T + 10, W // NC, 3), 255, np.uint8)] * (NC - len(cells)); return np.hstack(cells)


def spread(ix, key, n=NC):
    """n examples evenly spread over the ranking by v25's score, best to worst: the failures are always in"""
    o = np.array(ix)[np.argsort(-key[ix])]; return [int(o[int(q)]) for q in np.linspace(.03 * len(o), .97 * len(o) - 1e-6, n)] if len(o) >= n else [int(i) for i in o]


def chart(D, J, R, sr):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    col = ['#2a78d6', '#eb6834', '#1baa78']; fig, ax = plt.subplots(1, 2, figsize=(16, 4.6), dpi=100, sharey=True)
    for a, who, nm in zip(ax, ('person_near', 'person_far'), ('nearer person', 'farther person')):
        ix = [i for i, s in enumerate(R) if s['name'].startswith(who)]; Z = np.array([R[i]['Z'] for i in ix]); o = np.argsort(-Z)
        for (lab, key), c in zip(J['methods'], col):
            m = np.log(np.maximum(sr[key][ix], 1e-6) / J['levels'][key]) if key == 'v25' else (sr[key][ix] - J['levels'][key]) * J['slope'][key]; med = np.array([np.median(m[np.abs(Z - z) < 24]) for z in Z[o]]); a.scatter(Z, np.clip(m, -8, 6), s=12, color=c, alpha=.35, linewidths=0); a.plot(Z[o], np.clip(med, -8, 6), color=c, lw=2.2, label=lab)
        a.axhline(0, color='#555', lw=1.2); a.text(897, .2, 'level: 1 false in 1000 clear places', fontsize=11, color='#444'); a.set_xlim(905, 295); a.set_title(f'Ride, {nm} (report only)', fontsize=14, loc='left'); a.set_xlabel('distance, m', fontsize=12); a.grid(alpha=.25); a.tick_params(labelsize=11); [a.spines[k].set_visible(False) for k in ('top', 'right')]
    ax[0].set_ylabel('evidence above the level (ln)', fontsize=12); ax[0].legend(fontsize=12, loc='lower right', frameon=False); fig.tight_layout(); b = io.BytesIO(); fig.savefig(b, format='png'); im = cv2.imdecode(np.frombuffer(b.getvalue(), np.uint8), 1); return cv2.resize(im, (W, int(im.shape[0] * W / im.shape[1])), interpolation=cv2.INTER_AREA)


def main():
    D, jf, out = sys.argv[1:]; J = json.load(open(jf, encoding='utf-8')); S = pickle.load(open(D + '/check.pkl', 'rb')); Q = pickle.load(open(D + '/ridep.pkl', 'rb')); s = dict(np.load(D + '/scores_check.npz')); r = dict(np.load(D + '/scores_ridep.npz')); at = lambda d, i: {k: d[k][i] for k in J['levels']}; P = [band(J['title'], 34, J['sub'])]; g = lambda k, v: np.array([q.get(k) == v for q in S]); Z = np.array([q['Z'] for q in S]); real = g('group', 'real'); v = s['v25']
    for lo, hi, nm in ((270, 340, '300'), (440, 500, '450'), (560, 640, '600'), (700, 800, '750')):
        ix = np.where(real & (Z >= lo) & (Z < hi))[0]; f = ', '.join(f"{lab} {(s[k][ix] > J['levels'][k]).mean() * 100:.0f} %" for lab, k in J['methods']); P += [band(f'Real persons at about {nm} m: found of {len(ix)}: {f}'), row([cell(S[i], at(s, i), J, True) for i in spread(ix, v)])]
    neg = np.where(g('group', 'clear') & (Z >= 450))[0]; used, pick = set(), []; new = J['methods'][1][1]
    for key in ('v25', new):
        n = 0
        for i in neg[np.argsort(-s[key][neg])]:
            pl = S[i]['name'].split('/')[0] if S[i]['src'] != 'ride' else 'ride' + str(round(float(S[i]['Z']) / 60)) + S[i]['name'][8:9]
            if pl not in used and n < (3 if key == new else 2):
                used.add(pl); pick.append(int(i)); n += 1
    P += [band('Nobody there: the clear places with the highest scores (2 by v25, 3 by the new network), one per scene'), row([cell(S[i], at(s, i), J, False) for i in pick])]
    for who, nm in (('person_near', 'nearer'), ('person_far', 'farther')):
        ix = np.array([i for i, q in enumerate(Q) if q['name'].startswith(who)]); z = np.array([Q[i]['Z'] for i in ix]); P += [band(f'Ride, {nm} person (report only, chose nothing): the frame closest to 750, 600, 525, 450, 300 m'), row([cell(Q[ix[np.argmin(abs(z - t))]], at(r, ix[np.argmin(abs(z - t))]), J, True) for t in (750, 600, 525, 450, 300)])]
    P.append(chart(D, J, Q, r)); cv2.imwrite(out, np.vstack(P), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(np.vstack(P).shape)


if __name__ == '__main__':
    main()
