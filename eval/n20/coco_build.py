"""N20: COCO 2017 part (runs on the CPU server). Images only with licences CC BY 2.0, CC BY-SA 2.0, 'no known copyright restrictions' or US government work (COCO licence ids 4, 5, 7, 8); annotations CC BY 4.0.
    python coco_build.py annotations/instances_train2017.json work_dir --images 7000 --workers 2
Writes coco.npz (patches, hp, rows, meta) and coco_cuts.pkl (person / object cut-outs and texture pictures for the other builder). Split by image: image id % 10 == 0 -> dev."""
import argparse, collections, json, os, pickle, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
import cv2
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import render as R  # noqa: E402
OUT = {'bicycle', 'car', 'motorcycle', 'bus', 'train', 'truck', 'boat', 'traffic light', 'fire hydrant', 'stop sign', 'parking meter', 'bench', 'horse', 'sheep', 'cow', 'elephant', 'bear', 'zebra', 'giraffe', 'skis', 'snowboard', 'kite', 'frisbee', 'baseball bat', 'surfboard', 'skateboard', 'airplane', 'bird', 'dog', 'umbrella'}
OBJ = OUT - {'skis', 'baseball bat', 'frisbee'}
UPR = {'traffic light', 'fire hydrant', 'stop sign', 'parking meter', 'umbrella', 'surfboard', 'dog', 'bird', 'giraffe', 'kite', 'boat'}


def cut(img, a):
    x, y, w, h = [int(round(v)) for v in a['bbox']]
    if isinstance(a['segmentation'], dict) or w < 4 or h < 8:
        return None
    m = np.zeros(img.shape[:2], np.uint8); cv2.fillPoly(m, [np.round(np.array(s).reshape(-1, 2)).astype(np.int32) for s in a['segmentation']], 1)
    n, cc, st, _ = cv2.connectedComponentsWithStats(m[max(0, y):y + h + 1, max(0, x):x + w + 1])
    if n < 2:
        return None
    k = 1 + int(np.argmax(st[1:, 4])); X, Y, W, H, q = st[k]
    if q < .3 * W * H or H < .9 * h:
        return None
    c, mm = img[max(0, y) + Y:max(0, y) + Y + H, max(0, x) + X:max(0, x) + X + W].copy(), (cc[Y:Y + H, X:X + W] == k).astype(np.uint8); s = min(1, 110 / H)
    return (cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_AREA), cv2.resize(mm, (max(1, round(W * s)), max(1, round(H * s))), interpolation=cv2.INTER_NEAREST)) if s < 1 else (c, mm)


def job(q):
    cv2.setNumThreads(1); path, im, A, seed = q; rng = np.random.RandomState(seed); img = cv2.imread(path); out, cuts = [], []
    if img is None:
        return out, cuts, None
    H, W = img.shape[:2]; B, pos, obj = [], [], []
    for a in A:
        x, y, w, h = a['bbox']; b = [x, y, x + w, y + h]
        if a['cat'] == 'person':
            ok = not a['iscrowd'] and a['stand'] and 18 <= h <= 330; b = b + [1 if ok else 2]; B.append(b)
            if ok:
                pos.append((a, b, h))
        else:
            B.append(b + [3 if a['cat'] in OBJ else 0])
            if a['cat'] in OBJ and not a['iscrowd'] and h >= 14 and w >= 4:
                obj.append((a, b, h))
    for a, b, h in list(pos):                                              # half hidden behind or merged with another person: ignore region, not an example
        if any(c is not b and c[4] in (1, 2) and max(0, min(b[2], c[2]) - max(b[0], c[0])) * max(0, min(b[3], c[3]) - max(b[1], c[1])) > .25 * (b[2] - b[0]) * h for c in B):
            b[4] = 2
    pos = [(a, b, h) for a, b, h in pos if B and b[4] == 1]; keep = [b for b in B if b[4]]
    def add(foot, hpf, kind, hp=None, sd=.5, **k):
        hi = min(25.5, hpf / 1.1)
        if hi < 8:
            return
        hp = hp or float(np.exp(rng.uniform(np.log(8), np.log(hi)))); r = hpf / hp
        if R.S * r > 1.25 * min(H, W):                                     # the view must come from the picture, not from mirrored borders
            hp = R.S * hpf / (1.2 * min(H, W)); r = hpf / hp
            if hp > hi:
                return
        o = R.offs(hp, rng, sd) if kind != 'none' else np.zeros(2); low, M = R.region(img, np.asarray(foot) + o * r, r, rng); p, rows = R.finish(low, R.move(M, keep), rng); out.append((p, hp, rows, dict(kind=kind, src='coco', place=f"coco{im['id']}", paste=False, **k)))
    for i in rng.permutation(len(pos))[:3]:
        a, b, h = pos[i]; hf = h * rng.uniform(.9, 1.15)
        for _ in range(2):
            add(((b[0] + b[2]) / 2, b[3]), hf, 'person')
    for i in rng.permutation(len(obj))[:2]:
        a, b, h = obj[i]; up = a['cat'] in UPR; add(((b[0] + b[2]) / 2, b[3]), h * rng.uniform(.7, 1.6) if up or h > 1.2 * (b[2] - b[0]) else h * rng.uniform(1.0, 2.2), 'object', cat=a['cat'])
    per = [b for b in B if b[4] in (1, 2)]
    for _ in range(2):                                                     # nothing, anywhere in the picture
        hf = float(np.exp(rng.uniform(np.log(16), np.log(160)))); foot = (rng.uniform(.05, .95) * W, rng.uniform(.25, .98) * H)
        if not any(b[0] < foot[0] + hf and b[2] > foot[0] - hf and b[1] < foot[1] + .5 * hf and b[3] > foot[1] - 1.2 * hf for b in per):
            add(foot, hf, 'none')
    if rng.uniform() < .5:
        for a, b, h in pos[:2]:
            if 50 <= h:
                c = cut(img, a); cuts += [('person', im['id'], c)] if c else []
        for a, b, h in obj[:2]:
            if 40 <= h and h > .5 * (b[2] - b[0]):
                c = cut(img, a); cuts += [(a['cat'], im['id'], c)] if c else []
    big = any((b[2] - b[0]) * (b[3] - b[1]) > .12 * H * W for b in B); return out, cuts, None if per or big else cv2.resize(img, None, fx=.75, fy=.75, interpolation=cv2.INTER_AREA)


def pastes(q):
    """person, object and texture pastes on person-free COCO pictures"""
    cv2.setNumThreads(1); i, host, hid, c, tex, seed = q; rng = np.random.RandomState(seed); out = []; kind, cid, ct = c
    hp = float(np.exp(rng.uniform(np.log(8), np.log(25.5)))); H, W = host.shape[:2]; r = rng.uniform(1.0, 1.2 * min(H, W) / R.S); foot = (rng.uniform(.1, .9) * W, rng.uniform(.35, .95) * H); low, M = R.region(host, foot, r, rng); o = R.offs(hp, rng); f = np.array([56.0, 78.0]) - o
    h = hp * (rng.uniform(.85, 1.1) if kind == 'person' else rng.uniform(.35, 1.4))
    if kind == 'blob':
        ct = R.blob(tex, rng)
    low = R.paste(low, ct, f, min(h, ct[1].shape[0]), rng); p, rows = R.finish(low, [(f[0], f[1], h, h * ct[1].shape[1] / ct[1].shape[0], 1 if kind == 'person' else 3 if kind != 'blob' else 0)] if kind != 'blob' else [], rng)
    return p, hp, rows, dict(kind={'person': 'person', 'blob': 'none'}.get(kind, 'object'), cat=kind, src='coco', place=f'coco{cid}' if kind != 'blob' else f'coco{hid}', paste=True, host=f'coco{hid}')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('ann'); ap.add_argument('work'); ap.add_argument('--images', type=int, default=7000); ap.add_argument('--workers', type=int, default=2); ap.add_argument('--pastes', type=int, default=9000); a = ap.parse_args(); rng = np.random.RandomState(20)
    J = json.load(open(a.ann)); cat = {c['id']: c['name'] for c in J['categories']}; im = {i['id']: i for i in J['images'] if i['license'] in (4, 5, 7, 8)}; by = collections.defaultdict(list)
    for x in J['annotations']:
        if x['image_id'] in im:
            w, h = x['bbox'][2:]; I = im[x['image_id']]; y0, y1 = x['bbox'][1], x['bbox'][1] + h; fill = x['area'] / max(1, w * h)
            by[x['image_id']].append(dict(bbox=x['bbox'], iscrowd=x['iscrowd'], cat=cat[x['category_id']], segmentation=x['segmentation'], stand=h > 1.9 * w and h < 5.5 * w and .3 < fill < .85 and y1 < I['height'] - 3 and y0 > 2 and x['bbox'][0] > 2 and x['bbox'][0] + w < I['width'] - 2))
    lic = collections.Counter(i['license'] for i in im.values()); del J
    outd = [i for i in im if any(x['cat'] in OUT for x in by[i])]; good = [i for i in outd if any(x['cat'] == 'person' and x['stand'] and not x['iscrowd'] and x['bbox'][3] >= 18 for x in by[i])]; objs = [i for i in outd if not any(x['cat'] == 'person' for x in by[i])]
    print('images with a usable licence', len(im), dict(lic), 'outdoor', len(outd), 'with a standing person', len(good), 'without person', len(objs), flush=True)
    pick = list(rng.permutation(good)[:int(a.images * .65)]) + list(rng.permutation(objs)[:a.images - int(a.images * .65)]); d = os.path.join(a.work, 'img'); os.makedirs(d, exist_ok=True)
    def get(i):
        p = os.path.join(d, f'{i:012d}.jpg')
        if not os.path.exists(p):
            try:
                open(p, 'wb').write(urllib.request.urlopen(f'http://images.cocodataset.org/train2017/{i:012d}.jpg', timeout=20).read())
            except Exception:
                return None
        return p
    with ThreadPoolExecutor(12) as ex:
        ps = list(ex.map(get, [int(i) for i in pick]))
    print('downloaded', sum(p is not None for p in ps), flush=True); out, cuts, hosts = [], [], []
    with Pool(a.workers) as P:
        for (o, c, h), i in zip(P.imap(job, [(p, im[int(i)], by[int(i)], int(i) % 2 ** 31) for p, i in zip(ps, pick) if p], chunksize=20), [i for p, i in zip(ps, pick) if p]):
            out += o; cuts += c
            if h is not None and len(hosts) < 900:
                hosts.append((int(i), h))
        print('real patches', len(out), collections.Counter(x[3]['kind'] for x in out), 'cut-outs', collections.Counter('person' if c[0] == 'person' else 'object' for c in cuts), 'hosts', len(hosts), flush=True); dv = lambda i: int(i) % 10 == 0
        pers = [c for c in cuts if c[0] == 'person']; ob = [c for c in cuts if c[0] != 'person']; jobs = []
        for k in range(a.pastes):
            hid, h = hosts[rng.randint(len(hosts))]; pool = pers if k % 9 < 4 else ob if k % 9 < 7 else [('blob', hid, None)]; c = None
            while c is None or (c[0] != 'blob' and dv(c[1]) != dv(hid)):
                c = pool[rng.randint(len(pool))]
            jobs.append((k, h, hid, c, hosts[rng.randint(len(hosts))][1], k + 7))
        for k in range(0, len(jobs), 1500):
            out += P.map(pastes, jobs[k:k + 1500], chunksize=50)
    np.savez(os.path.join(a.work, 'coco.npz'), x=np.stack([o[0] for o in out]), hp=np.array([o[1] for o in out], np.float32), rows=np.stack([o[2] for o in out]))
    pickle.dump([o[3] for o in out], open(os.path.join(a.work, 'coco_meta.pkl'), 'wb')); pickle.dump(dict(cuts=cuts, tex=[h for _, h in hosts[:80]], tex_id=[i for i, _ in hosts[:80]]), open(os.path.join(a.work, 'coco_cuts.pkl'), 'wb'))
    print('patches', len(out), collections.Counter((o[3]['kind'], o[3]['paste']) for o in out))


if __name__ == '__main__':
    main()
