"""Dry-run helper: write FAKE server outputs (same formats as server/run_models.py) so score.py can be exercised before
the GPU run. The numbers are random and mean nothing.
    python eval/vision_compare/fake_outputs.py <out dir>
"""
import json, os, shutil, sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
V_BG = {2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 23, 24, 25, 26, 27, 28, 29, 30, 31, 36, 41, 43, 63, 64}


def main():
    out = sys.argv[1]
    os.makedirs(os.path.join(out, 'oneformer'), exist_ok=True)
    os.makedirs(os.path.join(out, 'depth'), exist_ok=True)
    rng = np.random.default_rng(1)
    man = os.path.join(HERE, 'manifest')
    images = json.load(open(os.path.join(man, 'images.json'), encoding='utf-8'))
    probes = json.load(open(os.path.join(man, 'probes.json'), encoding='utf-8'))
    gt = json.load(open(os.path.join(man, 'gt.json'), encoding='utf-8'))
    shutil.copy(os.path.join(HERE, 'oneformer_coco_id2label.ref.json'), os.path.join(out, 'oneformer_id2label.json'))
    lut = np.full(256, 125, np.uint8)                       # Vistas -> fake COCO ids
    for k in range(256):
        if k not in V_BG:
            lut[k] = 2
    lut[[19, 20, 21, 22]] = 0
    lut[12] = 98
    fh = {n: open(os.path.join(out, n + '.jsonl'), 'w', encoding='utf-8') for n in ('rtdetr', 'rtdetr18', 'owlv2', 'gdino', 'oneformer', 'depth')}
    for r in images:
        g = gt.get(r['id'])
        objs = g['objects'] if g else []

        def fake_dets(lab_p, lab_o):
            d = []
            for o in objs:
                if rng.random() < np.clip(o['h_px'] / 60, 0.1, 0.95):
                    b = [x + rng.normal(0, 2) for x in o['box']]
                    d.append([lab_p if o['group'] == 'person' else lab_o, round(float(rng.uniform(0.3, 0.95)), 3), b])
            for _ in range(rng.poisson(1.0)):
                x, y, hh = rng.uniform(0, 1200), rng.uniform(300, 700), rng.uniform(8, 80)
                d.append([['person', 'rock'][rng.integers(2)], round(float(rng.uniform(0.05, 0.6)), 3), [x, y - hh, x + hh / 2, y]])
            return d
        base = dict(id=r['id'], sec=0.05, w=1280, h=720)
        fh['rtdetr'].write(json.dumps(dict(base, dets=fake_dets('person', 'car'), dets_hi=fake_dets('person', 'car'))) + '\n')
        fh['rtdetr18'].write(json.dumps(dict(base, dets=fake_dets('person', 'car'), dets_hi=fake_dets('person', 'car'))) + '\n')
        fh['owlv2'].write(json.dumps(dict(base, dets=fake_dets('person', 'box'))) + '\n')
        fh['gdino'].write(json.dumps(dict(base, dets=fake_dets('child', 'debris'))) + '\n')
        if r.get('seg') and os.path.exists(os.path.join(ROOT, r['seg'])):
            lab = np.array(Image.open(os.path.join(ROOT, r['seg'])))
            Image.fromarray(lut[lab]).save(os.path.join(out, 'oneformer', r['id'] + '.png'))
            fh['oneformer'].write(json.dumps(dict(base, png='oneformer/' + r['id'] + '.png')) + '\n')
        v = np.arange(540, dtype=np.float32)[:, None] / 0.75
        d = np.repeat((0.002 * (v - 100)), 960, 1).astype(np.float32)   # smooth: small PNGs (local disk is tight)
        for o in objs:
            if rng.random() < 0.6:
                x0, y0, x1, y1 = [int(q * 0.75) for q in o['box']]
                d[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = 0.002 * (o['box'][3] - 100)
        mn, mx = float(d.min()), float(d.max())
        Image.fromarray(np.round((d - mn) / (mx - mn) * 65535).astype(np.uint16)).save(os.path.join(out, 'depth', r['id'] + '.png'))
        fh['depth'].write(json.dumps(dict(base, png='depth/' + r['id'] + '.png', min=mn, max=mx, shape=[540, 960])) + '\n')
    for f in fh.values():
        f.close()
    for vm in ('vlm_smol', 'vlm_qwen25'):
        with open(os.path.join(out, vm + '.jsonl'), 'w', encoding='utf-8') as f:
            for p in probes:
                hz = p['kind'] in ('hazard', 'ride_hazard')
                q = lambda: dict(p_yes=round(float(rng.beta(4, 2) if hz else rng.beta(1, 6)), 4), mass=0.9, top='No', sec=0.12, n_tok=300)
                f.write(json.dumps(dict(id=p['id'], q1=q(), q2=q())) + '\n')
        json.dump(dict(stage=vm, dtype='torch.float16'), open(os.path.join(out, vm + '.meta.json'), 'w', encoding='utf-8'))
    for n in ('rtdetr', 'rtdetr18', 'owlv2', 'gdino', 'oneformer', 'depth'):
        with open(os.path.join(out, n + '_lat.jsonl'), 'w', encoding='utf-8') as f:
            for k in range(40):
                m = float(rng.uniform(0.02, 0.4))
                f.write(json.dumps(dict(id=f'x{k}', k=k, m2f_full=0.25, m2f_crop=0.13, model=m, pair=0.13 + m, max_mem_gb=3.0)) + '\n')
        json.dump(dict(stage=n, dtype='torch.float16'), open(os.path.join(out, n + '.meta.json'), 'w', encoding='utf-8'))
    print('fake outputs in', out)


if __name__ == '__main__':
    main()
