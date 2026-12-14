"""Re-render the person scenes of the synthetic suite with the calibrated realistic paste (eval/paste_real.py).

Same scenes, positions, sizes, radar, INS and labels as eval/inject_synth.py / inject_synth2.py / inject_synth3.py; only the
PERSON pastes change (eval/paste_real.paste_real with the chosen settings, feet at a sub-pixel position, cut-out colour and
mask from the same person-label cut as the old pastes). Non-person objects are pasted exactly as before. Frames are written
with the JPEG quantisation tables of the host ride frame. The existing modules are imported from the main working folder
(--main, read-only: they need the ride frames and segmentation) and are not edited.

    python eval/inject_synth_real.py --main <home_assignment folder> --settings chosen.json --out <dir> A B D E F G I J
Writes <dir>/scen<X>_real/{frames/, frames.csv, ins.csv, radar.json, labels.json, truth.json}.
"""
import argparse, csv, json, os, shutil, sys
import cv2, numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paste_real as PR  # noqa: E402

PERSON_KINDS = ('person_a', 'person_b', 'P1', 'P2', 'P3', 'P4')
AB_CUTS = {'P1': 0, 'P2': 1, 'P3': 0, 'P4': 1}          # scene A / B objects: index into FAR_CUTS
AB_HUE = {'P3': 90}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--method', default='new', choices=['new', 'old'], help="'old' = inject_synth.paste for persons too (same JPEG encoder as 'new'; fairness control)"); ap.add_argument('--main', required=True); ap.add_argument('--packages', default=None, help='folder with scen<X>/ (default <main>/eval/synth)'); ap.add_argument('--settings', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('scenes', nargs='+')
    a = ap.parse_args()
    sys.path.insert(0, os.path.join(a.main, 'eval'))
    import inject_synth as IS, label_crops as LC, synth_objects as SO   # noqa: E402  (ride data, read-only)
    settings = json.load(open(a.settings, encoding='utf-8'))
    lib = SO.library_ext()

    def person_cut(i, u_hint, min_h=60):
        """Same blob choice as IS.cutout, returning (colour crop, mask) without the extra erosion."""
        img = cv2.imread(os.path.join(a.main, LC.frames[i][2]))
        lab = np.array(Image.open(os.path.join(IS.SEG, 'labels', IS.stem(i) + '.png')))
        m = np.isin(lab, IS.PERSON_IDS).astype(np.uint8)
        n, cc, st, ce = cv2.connectedComponentsWithStats(m, 8)
        best = min((k for k in range(1, n) if st[k][3] >= min_h), key=lambda k: abs(ce[k][0] - u_hint))
        x, y, w, h, _ = st[best]
        return img[y:y + h, x:x + w].copy(), (cc[y:y + h, x:x + w] == best).astype(np.uint8)

    far = [person_cut(*c) for c in IS.FAR_CUTS]
    kind_cut = {'person_a': far[0], 'person_b': far[1]}

    def hue(cut, dh):
        col, m = cut
        hsv = cv2.cvtColor(col, cv2.COLOR_BGR2HSV); hsv[:, :, 0] = (hsv[:, :, 0].astype(int) + dh) % 180
        return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR), m

    for sc in a.scenes:
        src = os.path.join(a.packages or os.path.join(a.main, 'eval', 'synth'), f'scen{sc}')
        truth = json.load(open(os.path.join(src, 'truth.json'), encoding='utf-8'))
        base = os.path.join(a.out, f'scen{sc}_' + ('real' if a.method == 'new' else 'oldenc')); fd = os.path.join(base, 'frames')
        shutil.rmtree(base, ignore_errors=True); os.makedirs(fd)
        objs = []
        for o in truth['objects']:
            o = dict(o)
            if o['name'] in AB_CUTS:                               # scenes A, B (inject_synth.make_package)
                c = far[AB_CUTS[o['name']]]
                o['_cut'] = hue(c, AB_HUE[o['name']]) if o['name'] in AB_HUE else c
                o['_person'] = True; o['scale'] = 1.0
            else:
                o['_person'] = o['kind'] in kind_cut
                if o['_person']:
                    o['_cut'] = kind_cut[o['kind']]
            objs.append(o)
        rows = list(csv.DictReader(open(os.path.join(src, 'frames.csv'), encoding='utf-8')))
        with open(os.path.join(base, 'frames.csv'), 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f); w.writerow(['index', 'time_ms', 'file'])
            for r in rows:
                i = int(r['index']); _, t, fn = LC.frames[i]
                host_path = os.path.join(a.main, fn)
                img = cv2.imread(host_path)
                rng = np.random.default_rng(1000 * i + 7)
                for ob in sorted(objs, key=lambda o: -o['s']):
                    p = IS.place(i, ob['s'], ob.get('lat', 0.0))
                    if not p:
                        continue
                    if ob['_person']:
                        hp = p['hp'] * ob.get('scale', 1.0) if ob['name'] not in AB_CUTS else p['hp']
                        col, m = ob['_cut']
                        keep = ob.get('keep_top', 1.0) or 1.0
                        u, v = p['u'], p['v']
                        s = dict(settings)
                        if keep < 1.0:                              # lower part hidden: crop the cut-out, no shadow
                            hh = max(1, int(round(m.shape[0] * keep)))
                            col, m = col[:hh], m[:hh]
                            v = v - hp * (1 - keep); hp = hp * keep; s['shadow'] = 0.0
                        if a.method == 'old':
                            PR.paste_old(img, PR.to_bgra_old((col, m)), u, v, hp)
                        else:
                            PR.paste_real(img, (col, m), u, v, hp, s, rng)
                    else:
                        o = lib[ob['kind']]
                        IS.paste(img, o['img'], p['u'], p['v'], IS.F * o['height_m'] * ob['scale'] / p['Z'])
                PR.write_jpeg_like(os.path.join(fd, IS.stem(i) + '.jpg'), img, host_path)
                w.writerow([i, t, f'frames/{IS.stem(i)}.jpg'])
        for fn in ('ins.csv', 'radar.json', 'truth.json', 'labels.json'):
            if os.path.exists(os.path.join(src, fn)):
                shutil.copy(os.path.join(src, fn), os.path.join(base, fn))
        print(sc, 'rendered', len(rows), 'frames ->', base, flush=True)


if __name__ == '__main__':
    main()
