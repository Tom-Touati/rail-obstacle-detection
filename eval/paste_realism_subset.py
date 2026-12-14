"""Paste-realism subset (pre-registered in eval/out/paste_realism_prereg.md, section 3).

Real person instances of RailGoerl24 with a host frame (same scenario, person absent, same background) and a cut-out
(a larger real person from another scenario of the same split). Deterministic: seed 20261210, sha1 order.

    python eval/paste_realism_subset.py --data <railgoerl24 dir with frames/, seg/labels/, truth.json> --out subset.json
"""
import argparse, hashlib, json, os
import cv2, numpy as np
from PIL import Image

TIERS = [0.0, 10.0, 13.0, 16.0, 20.0, 25.0, 30.0, 45.0]
PERSON_IDS = (19, 20, 21, 22)
EXCLUDE_TAGS = {'lying', 'crouching', 'children', 'costume', 'train_moving'}
QUOTA = 30                      # per tier AND per split (amendment A1)
SEED = 20261210


def tier_of(h):
    t = 0
    for k, e in enumerate(TIERS):
        if h >= e:
            t = k
    return t


def sha(s):
    return hashlib.sha1((str(SEED) + s).encode()).hexdigest()


def touches(a, b, grow, mn):
    """box a enlarged by grow (fraction, min mn px each side) intersects box b"""
    w, h = a[2] - a[0], a[3] - a[1]
    gx, gy = max(mn, grow * w), max(mn, grow * h)
    return not (b[2] < a[0] - gx or b[0] > a[2] + gx or b[3] < a[1] - gy or b[1] > a[3] + gy)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    T = json.load(open(os.path.join(a.data, 'truth.json'), encoding='utf-8'))
    scen = {}
    for t in T:
        scen.setdefault(t['scenario'], []).append(t)
    for s in scen:
        scen[s].sort(key=lambda t: t['stem'])
    ranked = sorted(scen, key=sha)
    split = {s: ('FIT' if i % 2 == 0 else 'HOLD') for i, s in enumerate(ranked)}
    gray = {}

    def G(stem):
        if stem not in gray:
            gray[stem] = cv2.imread(os.path.join(a.data, 'frames', stem + '.jpg'), cv2.IMREAD_GRAYSCALE).astype(np.float32)
        return gray[stem]

    def isolated(t, bi, grow=0.3, mn=8):
        b = t['boxes'][bi]['box']
        return not any(touches(b, o['box'], grow, mn) for oi, o in enumerate(t['boxes']) if oi != bi)

    def standing(t, b):
        w, h = b['box'][2] - b['box'][0], b['box'][3] - b['box'][1]
        return b['cls'] == 'person' and not b['truncated'] and h / max(w, 1) >= 1.6 and not (EXCLUDE_TAGS & set(t['tags']))

    # candidate real instances
    cands = []
    for s, frames in scen.items():
        for t in frames:
            for bi, b in enumerate(t['boxes']):
                if standing(t, b) and (b['box'][3] - b['box'][1]) >= 8 and isolated(t, bi):
                    cands.append((s, t, bi))
    cands.sort(key=lambda c: sha(f"{c[1]['stem']}_{c[2]}"))

    def find_host(s, t, bi):
        b = t['boxes'][bi]['box']
        x0, y0, x1, y1 = [int(round(v)) for v in b]
        w, h = x1 - x0, y1 - y0
        g1x, g1y = max(12, int(0.5 * w)), max(12, int(0.5 * h))
        g2x, g2y = max(12, int(1.5 * w)), max(12, int(1.5 * h))
        H, W = 720, 1280
        ring = np.zeros((H, W), bool)
        ring[max(0, y0 - g2y):min(H, y1 + g2y), max(0, x0 - g2x):min(W, x1 + g2x)] = True
        ring[max(0, y0 - g1y):min(H, y1 + g1y), max(0, x0 - g1x):min(W, x1 + g1x)] = False
        if ring.sum() < 50:
            return None
        frames = scen[s]
        i0 = frames.index(t)
        for d in sorted(range(len(frames)), key=lambda j: abs(j - i0)):
            o = frames[d]
            if o is t or any(touches(b, ob['box'], 0.5, 12) for ob in o['boxes']):
                continue
            if abs(float(np.mean(np.abs(G(o['stem'])[ring] - G(t['stem'])[ring])))) <= 5.0:
                return o['stem']
        return None

    # cut-out pool per scenario: standing isolated persons of height >= 40 px (amendment A3: same scenario, other moment)
    pool = {}
    for s_, frames in scen.items():
        for fi, t in enumerate(frames):
            for bi, b in enumerate(t['boxes']):
                if standing(t, b) and (b['box'][3] - b['box'][1]) >= 40 and isolated(t, bi, 0.1, 4):
                    pool.setdefault(s_, []).append(dict(scenario=s_, stem=t['stem'], fi=fi, box=b['box'], h=b['box'][3] - b['box'][1]))
    for k in pool:
        pool[k].sort(key=lambda c: sha(c['stem'] + str(c['box'])))

    count = {(sp, k): 0 for k in range(len(TIERS)) for sp in ('FIT', 'HOLD')}
    out = []
    for s, t, bi in cands:
        b = t['boxes'][bi]['box']
        h = b[3] - b[1]
        tr = tier_of(h)
        if count[(split[s], tr)] >= QUOTA:
            continue
        host = find_host(s, t, bi)
        if host is None:
            continue
        fi0 = scen[s].index(t)
        elig = [c for c in pool.get(s, []) if abs(c['fi'] - fi0) >= 10 and c['h'] >= h]
        ok = [c for c in elig if 1.4 * h <= c['h'] <= 8 * h] or elig
        if not ok:
            continue
        cut = ok[int(sha(f"cut{t['stem']}_{bi}"), 16) % len(ok)]
        count[(split[s], tr)] += 1
        out.append(dict(id=f"{t['stem']}_{bi}", scenario=s, split=split[s], tier=tr, stem=t['stem'], host=host, box=b,
                        cut=cut, seed=int(sha(f"seed{t['stem']}_{bi}")[:8], 16)))
        if all(c >= QUOTA for c in count.values()):
            break
    json.dump(dict(seed=SEED, quota=QUOTA, split=split, instances=out), open(a.out, 'w', encoding='utf-8'), indent=0)
    print('instances per (split, tier)', {f'{k[0]}{k[1]}': v for k, v in count.items()}, 'FIT', sum(o['split'] == 'FIT' for o in out), 'HOLD', sum(o['split'] == 'HOLD' for o in out))


if __name__ == '__main__':
    main()
