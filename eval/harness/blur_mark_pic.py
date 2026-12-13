"""Picture of study exp/blur-mark: example crops raw / edge-blurred / others-blurred / marked for r2 and a worker (crop at the echo's own row; plus the
namer's body-centred crop), and the scores over range per method. Reads the study outputs only.
    python blur_mark_pic.py ECHO.json STRIP.json CROPDIR_ECHO CROPDIR_BODY OUT.jpg"""
import json, os, sys
import cv2
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from blur_mark_study import edge, others, marked


def main(ej, sj, cde, cdb, outp):
    E = json.load(open(ej, encoding='utf-8')); S = json.load(open(sj, encoding='utf-8')); R = [r for r in E['records'] if r['pk'] == 'ride']
    metas = [json.loads(l) for l in open(os.path.join(cde, 'ride', 'meta.jsonl'), encoding='utf-8') if l.strip()]
    byk = {}
    for m in metas: byk.setdefault(m['k'], []).append(m)

    def pick(grp, z0):
        c = [r for r in R if r['grp'] == grp]; return min(c, key=lambda r: abs(r['z'] - z0)) if c else None
    ex = [x for x in [pick('ride empty switch', 470), pick('ride worker', 470), pick('ride empty switch', 250)] if x]
    fig = plt.figure(figsize=(15, 4 + 3.0 * len(ex)))
    gs = fig.add_gridspec(len(ex) + 2, 5)
    for i, r in enumerate(ex):
        im = cv2.imread(os.path.join(cde, 'ride', r['fn'])); zs = [o['z'] for o in byk.get(r['k'], []) if o['id'] != r['id']]
        ib = cv2.imread(os.path.join(cdb, 'ride', r['fn']))
        panels = [('namer crop (body-centred)', ib), ('raw (echo row)', im), ('edge-blurred', edge(im, r['z'])), ('others-blurred', others(im, r['z'], zs)[0]), ('marked', marked(im, r['z']))]
        for j, (t, x) in enumerate(panels):
            ax = fig.add_subplot(gs[i, j]); ax.axis('off')
            if x is None: continue
            ax.imshow(x[..., ::-1]); ax.axhline(192, color='y', lw=0.5, ls=':')
            sc = {1: r['raw'], 2: r['edge'], 3: r['others'], 4: r['marked']}.get(j)
            ax.set_title(f"{r['id']} {r['grp'].replace('ride ', '')} {r['z']:.0f} m\n{t}" + (f"  margin {sc:+.2f}" if sc is not None else ''), fontsize=8)
    cols = {'ride worker': 'tab:red', 'ride empty switch': 'tab:blue'}
    for j, meth in enumerate(['raw', 'edge', 'others', 'marked']):
        ax = fig.add_subplot(gs[len(ex):, j])
        for g, c in cols.items():
            x = [(r['z'], r[meth]) for r in R if r['grp'] == g]
            if x: x = np.array(x); ax.scatter(x[:, 0], x[:, 1], s=4, c=c, label=g.replace('ride ', ''))
        X = [r for r in E['records'] if r['pk'] != 'ride']
        for g, c, mk in [('thing', 'tab:orange', '^'), ('empty switch', 'tab:cyan', 'v')]:
            x = [(r['z'], r[meth]) for r in X if (g == 'thing') == r['grp'].startswith('ext thing')]
            if x: x = np.array(x); ax.scatter(x[:, 0], x[:, 1], s=6, c=c, marker=mk, label='ext ' + g)
        ax.axhline(0, color='k', lw=0.5); ax.set_xlabel('echo range (m)'); ax.set_title(f'dino.txt margin, {meth}', fontsize=9)
        if j == 0: ax.legend(fontsize=7)
    ax = fig.add_subplot(gs[len(ex):, 4])
    for k, v in S['first'].items():
        g = k.split(' ', 1)[1]; c = {'ride worker': 'tab:red', 'ride r2': 'tab:blue', 'ride r4': 'tab:purple', 'ride tripod': 'tab:green', 'ext empty switch': 'tab:cyan'}.get(g, 'tab:orange')
        s = np.array(v['series']); ax.plot(s[:, 0], s[:, 1], '-', lw=0.8, c=c, label=g if g.startswith('ride') or g == 'ext empty switch' else 'ext thing')
    h, l = ax.get_legend_handles_labels(); u = dict(zip(l, h)); ax.legend(u.values(), u.keys(), fontsize=7)
    ax.axhline(S['ZT'], color='k', lw=0.5, ls='--'); ax.set_xlabel('echo range (m)'); ax.set_title('strip Z at the echo (max of 2 terms)', fontsize=9)
    fig.tight_layout(); fig.savefig(outp, dpi=80); print(outp)


if __name__ == '__main__':
    main(*sys.argv[1:6])
