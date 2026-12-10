"""Builds the DEV / CHECK frame lists of eval/out/turnout_iter_amendment.md section 2 (frozen). No detector output is read.

    python eval/turnout_iter_sets.py build [--main DIR]      -> eval/labels/turnout_iter_sets.json (+ list of mixed-scenario frames to label by eye)
    python eval/turnout_iter_sets.py sheets --out DIR --frames DIR   contact sheets of the mixed-scenario frames (raw frames needed)
"""
import argparse, json, os, sys
import numpy as np

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
MIXED = ['Random_Fahrt', 'Random_Fahrt mit Zug_Umpositionierung']


def grid(stems, k, n=29):
    idx = np.round(np.linspace(0, len(stems) - 1, n)).astype(int)
    return stems[idx[k]]


def build(a):
    main = a.main
    geo = json.load(open(os.path.join(PKG, 'eval/out/cue_refit_geometry.json')))['scenarios']
    hr = json.load(open(os.path.join(PKG, 'eval/labels/turnout_HR.json')))['labels']
    seg = os.path.join(main, 'eval/external/railgoerl24/seg/labels')
    allstems = sorted(f[:-4] for f in os.listdir(seg) if f.endswith('.png'))
    scen = sorted(s for s in geo if geo[s].get('clean'))                                           # all 39 clean scenarios, sorted by name
    out = dict(sets={'DEV': {'ride': [], 'RG': []}, 'CHECK': {'ride': [], 'RG': []}}, untouched=[], mixed_to_label=[])
    # RailGoerl24
    plain = [s for s in scen if s not in MIXED]
    for pos, s in enumerate(plain):
        stems = [x for x in allstems if x.split('_')[0] == geo[s]['prefix']]
        hrl = [e['label'] for e in hr if e['scenario'] == s]
        hrs = {e['stem'] for e in hr if e['scenario'] == s}
        assert len(set(hrl)) == 1 and len(hrl) == 8, (s, hrl)
        grp = ['DEV', 'CHECK', None][pos % 3]
        if grp is None:
            out['untouched'].append(s); continue
        for k in (5, 11, 17, 23):
            st = grid(stems, k)
            if st in hrs:
                continue                                    # rounding hit an HR frame: dropped
            out['sets'][grp]['RG'].append(dict(scenario=s, stem=st, label=hrl[0], src='scenario HR label'))
    for s in MIXED:
        stems = [x for x in allstems if x.split('_')[0] == geo[s]['prefix']]
        hrs = {e['stem'] for e in hr if e['scenario'] == s}
        for k in range(1, 28, 2):
            st = grid(stems, k)
            if st in hrs:
                continue
            out['mixed_to_label'].append(dict(scenario=s, stem=st, k=k, set='DEV' if k <= 13 else 'CHECK'))
    # ride: nearest HV labels on both sides
    hv = {e['index']: e['label'] for e in json.load(open(os.path.join(PKG, 'eval/labels/turnout_HV.json')))['labels']}
    hidx = sorted(hv)
    for i in range(778):
        if i in hv or i % 6 not in (3, 0):
            continue
        lo = [j for j in hidx if j < i]; hi = [j for j in hidx if j > i]
        labs = {hv[j] for j in ([lo[-1]] if lo else []) + ([hi[0]] if hi else [])}
        if len(labs) == 1 and labs <= {'T', 'P'}:
            out['sets']['DEV' if i % 6 == 3 else 'CHECK']['ride'].append(dict(i=i, label=labs.pop(), src='HV neighbours'))
    out['rule'] = 'eval/out/turnout_iter_amendment.md section 2'
    json.dump(out, open(os.path.join(PKG, 'eval/labels/turnout_iter_sets.json'), 'w'), indent=1)
    for g in ('DEV', 'CHECK'):
        r = out['sets'][g]
        print(g, 'ride', len(r['ride']), {l: sum(x['label'] == l for x in r['ride']) for l in 'TP'}, 'RG', len(r['RG']), {l: sum(x['label'] == l for x in r['RG']) for l in 'SP'})
    print('untouched scenarios', len(out['untouched']), 'mixed frames to label', len(out['mixed_to_label']))


def sheets(a):
    import cv2
    man = json.load(open(os.path.join(PKG, 'eval/labels/turnout_iter_sets.json')))['mixed_to_label']
    os.makedirs(a.out, exist_ok=True)
    for s in MIXED:
        fr = [m for m in man if m['scenario'] == s]
        for part in range(0, len(fr), 7):
            tiles = []
            for m in fr[part:part + 7]:
                p = None
                for ext in ('.jpg', '.png', '.jpeg'):
                    q = os.path.join(a.frames, m['stem'] + ext)
                    if os.path.exists(q):
                        p = q; break
                im = cv2.imread(p); im = cv2.resize(im, (640, 360))
                cv2.putText(im, f"k={m['k']} {m['stem']}", (6, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                tiles.append(im)
            while len(tiles) % 2: tiles.append(np.zeros_like(tiles[0]))
            rows = [np.hstack(tiles[i:i + 2]) for i in range(0, len(tiles), 2)]
            cv2.imwrite(os.path.join(a.out, f"{s.replace(' ', '_')}_{part // 7}.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 80])
    print('sheets in', a.out)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('--main', default=os.environ.get('RAIL_MAIN', os.path.expanduser('~/v23/main')))
    ap.add_argument('--out'); ap.add_argument('--frames')
    a = ap.parse_args()
    {'build': build, 'sheets': sheets}[a.cmd](a)
