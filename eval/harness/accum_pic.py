"""Picture of study exp/accum-text (parts A and B).   python accum_pic.py A.json B.json ROWS_DIR CROPDIR PIC.jpg
A: far-crop person evidence (single picture vs leaky sum) over range for the ride's person-named echoes, with both levels; external tracks.
B: text margin (object prompts - empty prompts) over range for echoes called 'object at switch'; one example crop per group."""
import json, os, sys
import cv2
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

PERS = ('x_rg05a_A', 'x_rg05a_B', 'x_rg60_B', 'x_rgs29_B', 'x_rg46_A', 'x_rg48_A')
FREE = ('x_rg11_A', 'x_rg12_A', 'x_rg13_A', 'x_rg14_A', 'x_rg54_A', 'x_rg55_A', 'x_rg57a_A')


def person_echoes(rows_json):
    J = json.load(open(rows_json, encoding='utf-8'))
    return {r['_ctx']['echo'] for fr in J['rows'] for r in (fr or []) if r.get('class') == 'person' and (r.get('_ctx') or {}).get('echo') is not None}


def main(aj, bj, rows, cropdir, pic):
    A = json.load(open(aj, encoding='utf-8')); lvl = A['level_accum']; FT = A['numbers']['FAR_T']; ride_p = person_echoes(os.path.join(rows, 'ride.json'))
    fig = plt.figure(figsize=(20, 11)); gs = fig.add_gridspec(2, 4)
    ax = fig.add_subplot(gs[0, 0]); ax2 = fig.add_subplot(gs[0, 1]); ax3 = fig.add_subplot(gs[0, 2])
    for k, v in A['tracks'].items():
        pk, tid = k.split('/'); s = np.array(v['series'])
        if len(s) < 2: continue
        if pk == 'ride' and int(tid) in ride_p:
            ax.semilogy(s[:, 1], np.maximum(s[:, 2], 1e-4), '.-', ms=3, lw=0.8, label=f'ride echo {tid}'); ax2.plot(s[:, 1], s[:, 3], '.-', ms=3, lw=0.8, label=f'ride echo {tid}')
        elif pk in PERS or pk in FREE:
            ax3.plot(s[:, 1], s[:, 3], '-', lw=0.7, color='tab:green' if pk in PERS else 'tab:red', alpha=0.6)
    ax.axhline(FT, color='k', ls='--'); ax2.axhline(lvl, color='k', ls='--'); ax3.axhline(lvl, color='k', ls='--')
    ax.set_title('A1 ride, echoes v38e names person:\nsingle-picture far-crop peak (level 0.025)', fontsize=10); ax2.set_title(f'A2 same echoes: leaky sum, half-life 1 s\n(level {lvl:.2f}, set on external person-free)', fontsize=10)
    ax3.set_title('A3 external: leaky sum; green persons, red person-free', fontsize=10)
    for a in (ax, ax2, ax3): a.set_xlabel('range (m)'); a.invert_xaxis()
    ax.legend(fontsize=8); ax2.legend(fontsize=8)
    if bj and os.path.exists(bj):
        B = json.load(open(bj, encoding='utf-8')); R = B['records']; axb = fig.add_subplot(gs[1, 0:2])
        col = lambda g: 'tab:green' if g == 'ride worker' else 'tab:orange' if g == 'ride empty switch' else 'tab:blue' if g.startswith('ext thing') else 'tab:gray'
        for g in sorted({r['grp'] for r in R}):
            q = [r for r in R if r['grp'] == g]; axb.scatter([r['z'] for r in q], [r['margin'] for r in q], s=12 if g.startswith('ext thing') else 8, c=col(g), marker='o' if not g.startswith('ext thing') else '^', label=f'{g} ({len(q)})', alpha=0.7)
        axb.axhline(0, color='k', lw=0.5); axb.invert_xaxis(); axb.set_xlabel('range (m)'); axb.set_ylabel('margin (object - empty prompts)'); axb.legend(fontsize=8, ncol=2)
        axb.set_title('B1 dino.txt text margin on echoes called "object at switch"; AUC: ' + '; '.join(f"{k.split()[0]} m {v['auc']:.2f} ({v['n_obj']}/{v['n_empty']})" for k, v in B['auc'].items() if k.endswith('all') and v['auc'] is not None), fontsize=10)
        ex = []
        for g in ('ride worker', 'ride empty switch', 'ext empty switch'):
            q = sorted([r for r in R if r['grp'] == g], key=lambda r: r['z'])
            if q: ex.append((g, q[len(q) // 2]))
        q = sorted([r for r in R if r['grp'].startswith('ext thing')], key=lambda r: r['z'])
        if q: ex.append((q[len(q) // 2]['grp'], q[len(q) // 2]))
        for j, (g, r) in enumerate(ex[:4]):
            a = fig.add_subplot(gs[1, 2] if j < 2 else gs[1, 3]) if False else fig.add_axes([0.52 + 0.12 * j, 0.06, 0.11, 0.3])
            im = cv2.imread(os.path.join(cropdir, r['pk'], r['fn']))
            if im is not None: a.imshow(im[..., ::-1])
            a.set_title(f"{g}\n{r['pk']} {r['z']:.0f} m, margin {r['margin']:.2f}", fontsize=8); a.axis('off')
    axe = fig.add_subplot(gs[0, 3]); im = None
    for k, v in A['tracks'].items():
        pk, tid = k.split('/')
        if pk == 'ride' and int(tid) in ride_p and os.path.isdir(os.path.join(cropdir, 'ride')):
            meta = [json.loads(l) for l in open(os.path.join(cropdir, 'ride', 'meta.jsonl'), encoding='utf-8')]; m = [x for x in meta if x['tid'] == int(tid) and 380 <= x['z'] <= 460]
            if m: im = cv2.imread(os.path.join(cropdir, 'ride', m[0]['fn'])); axe.set_title(f"A4 example: ride echo {tid} at {m[0]['z']:.0f} m (namer crop)", fontsize=10); break
    if im is not None: axe.imshow(im[..., ::-1])
    axe.axis('off')
    fig.suptitle('Study exp/accum-text on v38e: A = accumulated far-crop person evidence, B = dino.txt "something on the switch?" margin (measurement only)', fontsize=12)
    fig.savefig(pic, dpi=75, pil_kwargs=dict(quality=88)); print('wrote', pic, sorted(ride_p))


if __name__ == '__main__':
    main(*sys.argv[1:6])
