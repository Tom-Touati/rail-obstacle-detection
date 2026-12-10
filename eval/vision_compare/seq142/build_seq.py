"""Issue #142: sequence manifest for the latency-free comparison (protocol: eval/out/tests/142_prereg.md).
Runs on the GPU server from the unpacked package (layout below), with any python that has numpy + opencv + pillow.

    python build_seq.py select   # frames + windows + blocks from the RailGoerl24 annotation folders (no model output)
    python build_seq.py prep     # RailGoerl24 frames: raw 1920x1080 -> 1280x720 (INTER_AREA, JPEG q92), as railgoerl_eval.py prep
    (baseline Mask2Former: tools/rails/segment_rails.py on pkg/img -> seg/labels, seg/rail)
    python build_seq.py gt       # GT, corridors, probes, run_models images.json; needs seg/rail (baseline output only)

Package layout (PKG = directory holding this script's parent 'code' tree):
    PKG/code/eval/vision_compare/{build_manifest.py, score.py, seq142/*.py}, PKG/code/eval/external/osdar_geom.py
    PKG/data/{frozen_images.json, pilot_probes.json, osdar_gt.json, e2e.json, scen_index.json}
    PKG/img/<id>.jpg (OSDaR23 and ride frames shipped; RailGoerl24 frames written by 'prep')
    PKG/manifest/ (written here)
Environment: RG_RAW (default ~/ext/railgoerl24_raw), SEG (default PKG/../seg).
"""
import glob, hashlib, json, math, os, sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PKG = os.path.abspath(os.path.join(CODE, '..'))
DATA = os.path.join(PKG, 'data')
MAN = os.path.join(PKG, 'manifest')
IMG = os.path.join(PKG, 'img')
RG_RAW = os.path.expanduser(os.environ.get('RG_RAW', '~/ext/railgoerl24_raw'))
SEG = os.path.expanduser(os.environ.get('SEG', os.path.join(PKG, '..', 'seg')))
sys.path.insert(0, os.path.join(CODE, 'eval', 'vision_compare'))
import build_manifest as BM  # noqa: E402  (frozen; reused for band/window/probes so the rules stay identical)

# ---------------- pre-registered constants (eval/out/tests/142_prereg.md section 3)
N_WIN = 5                  # window length (scored frame + 4 preceding)
RG_STEP = 15               # densest RailGoerl24 source-frame step on disk (annotated frames only)
OS_STEP = 2                # OSDaR23 is 10 Hz -> 5 fps
BLOCK_LEN = 8              # non-obstacle scenarios: blocks of 8 consecutive available frames
BLOCK_PER = 32             # ceil(n / 32) blocks per scenario, evenly spaced
CLUSTER_LEN = 8            # P2 bootstrap cluster: runs of 8 consecutive scored frames
N_LAT_RIDE = 40            # ride frames shipped for the run_models latency block only (never scored)
S = 1280 / 1920


def okey(s):
    return hashlib.sha1(s.encode('utf-8')).hexdigest()


def jload(p):
    return json.load(open(p, encoding='utf-8'))


def jdump(o, p):
    json.dump(o, open(p, 'w', encoding='utf-8'), indent=0, sort_keys=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for c in iter(lambda: fh.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def rg_scenarios():
    """sorted annotation folders, indexed exactly as railgoerl_eval.py prep did (stem prefix = index)."""
    dirs = sorted(d for d in glob.glob(os.path.join(RG_RAW, 'annots', '*', '*.mp4')) if os.path.isdir(d))
    idx = jload(os.path.join(DATA, 'scen_index.json'))
    out = []
    for si, d in enumerate(dirs):
        scen = os.path.basename(d)[:-4]
        assert idx.get(scen) == f'{si:02d}', (scen, si, idx.get(scen))     # same stems as the frozen comparison
        out.append((si, scen, d))
    assert len(out) == len(idx)
    return out


def rg_frames(si, scen, d):
    """available frames: annotation XML whose image exists -> {frame_no: (xml, img)}"""
    fr = {}
    for x in sorted(glob.glob(os.path.join(d, '*.xml'))):
        fn = ET.parse(x).getroot().findtext('filename')
        img = os.path.join(RG_RAW, 'imgs', os.path.basename(os.path.dirname(d)), os.path.basename(d), fn)
        if os.path.exists(img):
            fr[int(os.path.splitext(fn)[0][-8:])] = (x, img)
    return fr


def pick_blocks(nums, obstacle):
    """nums: sorted available frame numbers. Returns list of blocks (lists of frame numbers)."""
    n = len(nums)
    if n < N_WIN:
        return []
    if obstacle:
        return [list(nums)]
    L = min(BLOCK_LEN, n)
    B = math.ceil(n / BLOCK_PER)
    starts = sorted(set(int(s) for s in np.round(np.linspace(0, n - L, B))))
    return [list(nums[s:s + L]) for s in starts]


def select():
    os.makedirs(MAN, exist_ok=True)
    frozen = jload(os.path.join(DATA, 'frozen_images.json'))
    frozen_ids = {r['id'] for r in frozen if r['dataset'] in ('railgoerl24', 'osdar23')}
    pilot_scene = {r['scenario'] for r in frozen if r.get('pilot_scene')}
    src2id = {r['src']: r['id'] for r in frozen}
    pilot_ids = set()
    for p in jload(os.path.join(DATA, 'pilot_probes.json')):
        im = p['image']
        if im in src2id:
            pilot_ids.add(src2id[im])
        elif im.startswith('eval/external/railgoerl24/frames/'):
            pilot_ids.add('rg_' + os.path.splitext(os.path.basename(im))[0])
        elif im.startswith('eval/external/osdar23/'):
            seq = im.split('/')[3].split('_')[0]
            pilot_ids.add(f'os_{seq}_' + os.path.splitext(os.path.basename(im))[0])
    frames, scored = {}, {}
    # RailGoerl24
    for si, scen, d in rg_scenarios():
        fr = rg_frames(si, scen, d)
        nums = sorted(fr)
        obstacle = scen.startswith('Gegenstaende auf Gleis')
        split = BM.rg_split(scen)
        for bi, blk in enumerate(pick_blocks(nums, obstacle)):
            bid = f'rg_{si:02d}_b{bi:03d}'
            for f in blk:
                iid = f'rg_{si:02d}_{f:08d}'
                frames.setdefault(iid, dict(id=iid, dataset='railgoerl24', scenario=scen, split=split, frame=f,
                                            xml=fr[f][0], raw=fr[f][1], block=bid))
            avail = set(nums)
            sc_in_block = [f for f in blk[N_WIN - 1:] if all(f - RG_STEP * j in avail for j in range(1, N_WIN))]
            for k, f in enumerate(sc_in_block):
                iid = f'rg_{si:02d}_{f:08d}'
                if iid in scored:
                    continue
                win = [f'rg_{si:02d}_{f - RG_STEP * j:08d}' for j in range(N_WIN - 1, -1, -1)]
                assert all(w in frames for w in win), (iid, win)
                scored[iid] = dict(window=win, block=bid, cluster=f'{bid}_c{k // CLUSTER_LEN}')
    # OSDaR23: the frozen comparison's 10-frame sequences (10 Hz), every frame with a complete 5 fps window
    og = jload(os.path.join(DATA, 'osdar_gt.json'))
    byseq = defaultdict(list)
    for iid, g in og.items():
        byseq[iid.split('_')[1]].append(iid)
    for seq, ids in sorted(byseq.items()):
        ids = sorted(ids)
        nums = {int(i.split('_')[2]): i for i in ids}
        for i in ids:
            frames[i] = dict(id=i, dataset='osdar23', scenario=og[i]['scenario'], split=og[i]['split'],
                             frame=int(i.split('_')[2]), block=f'os_{seq}')
        for k, (f, iid) in enumerate(sorted((f, i) for f, i in nums.items() if all(f - OS_STEP * j in nums for j in range(1, N_WIN)))):
            scored[iid] = dict(window=[nums[f - OS_STEP * j] for j in range(N_WIN - 1, -1, -1)], block=f'os_{seq}',
                               cluster=f'os_{seq}_c0')
    for iid, s in scored.items():
        fr = frames[iid]
        s.update(dataset=fr['dataset'], split=fr['split'], scenario=fr['scenario'],
                 prev_scored=iid in frozen_ids, pilot_seen=iid in pilot_ids, pilot_scene=fr['scenario'] in pilot_scene)
    jdump(sorted(frames.values(), key=lambda r: r['id']), os.path.join(MAN, 'frames.json'))
    jdump(scored, os.path.join(MAN, 'windows.json'))
    print('frames', Counter((r['dataset'], r['split']) for r in frames.values()))
    print('scored', Counter((s['dataset'], s['split'], s['prev_scored'] or s['pilot_seen']) for s in scored.values()))


def prep():
    import cv2
    os.makedirs(IMG, exist_ok=True)
    n = 0
    for r in jload(os.path.join(MAN, 'frames.json')):
        if r['dataset'] != 'railgoerl24':
            continue
        dst = os.path.join(IMG, r['id'] + '.jpg')
        if os.path.exists(dst):
            continue
        img = cv2.imread(r['raw'])
        cv2.imwrite(dst, cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 92])
        n += 1
    print('prepared', n)


def rg_objects(xml):
    r = ET.parse(xml).getroot()
    boxes = []
    for o in r.iter('object'):
        name = o.findtext('classes/name') or o.findtext('name')
        b = o.find('bndbox')
        xy = [float(b.findtext(k)) * S for k in ('xmin', 'ymin', 'xmax', 'ymax')]
        boxes.append(dict(cls=name, box=xy, truncated=o.findtext('truncated') == '1'))
    return boxes


def rg_corridor(iid, g, f):
    import cv2
    if g is None:
        return []
    rail = cv2.imread(os.path.join(SEG, 'rail', iid + '.png'), cv2.IMREAD_UNCHANGED)
    b = BM.band(rail) if rail is not None else {}
    hh = g['h'] + 0.09
    corr = []
    for v in sorted(b):
        dv = v - g['v_h']
        if dv < 3:
            continue
        Z = f * hh / dv
        corr.append([v, round(b[v][0], 1), round(BM.CORR_HALF_M * f / Z, 1), round(Z, 2)])
    return corr


def build_gt():
    frames = {r['id']: r for r in jload(os.path.join(MAN, 'frames.json'))}
    win = jload(os.path.join(MAN, 'windows.json'))
    e2e = jload(os.path.join(DATA, 'e2e.json'))
    f, geo = e2e['f'], e2e['geo']
    og = jload(os.path.join(DATA, 'osdar_gt.json'))
    corr_all, gt = {}, {}
    for iid, r in sorted(frames.items()):
        if r['dataset'] == 'railgoerl24':
            corr_all[iid] = rg_corridor(iid, geo.get(r['scenario']), f)
        else:
            corr_all[iid] = og[iid]['corridor']
    for iid, s in sorted(win.items()):
        r = frames[iid]
        if r['dataset'] == 'osdar23':
            g = dict(og[iid])
        else:
            gg = geo.get(r['scenario'])
            corr = corr_all[iid]
            objs = []
            for k, x in enumerate(rg_objects(r['xml'])):
                x0, y0, x1, y1 = x['box']
                vf = min(BM.H - 1, y1)
                Z = lat = None
                if gg is not None and vf - gg['v_h'] >= 3:
                    Z = f * (gg['h'] + 0.09) / (vf - gg['v_h'])
                    c = BM.corr_at(corr, vf)
                    if c is not None:
                        lat = ((x0 + x1) / 2.0 - c[1]) * Z / f
                grp = 'person' if x['cls'] == 'person' else 'object'
                objs.append(dict(k=k, group=grp, cls=x['cls'], box=[round(q, 1) for q in x['box']],
                                 h_px=round(y1 - y0, 1), truncated=bool(x['truncated']),
                                 Z=None if Z is None else round(Z, 2), lat=None if lat is None else round(lat, 2)))
            g = dict(dataset='railgoerl24', split=r['split'], f_px=f, corridor=corr, objects=objs,
                     excuse=[o['box'] for o in objs])
        g.update(scenario=r['scenario'], window=s['window'], block=s['block'], cluster=s['cluster'],
                 prev_scored=s['prev_scored'], pilot_seen_orig=s['pilot_seen'], pilot_scene=s['pilot_scene'])
        gt[iid] = g
    ext = sorted(gt)
    probes = BM.make_probes(gt, ext, [])
    for p in probes:
        p['order'] = '0_' + okey(p['id'])
        p['file'] = 'img/' + p['image'] + '.jpg'
    probes.sort(key=lambda p: p['order'])
    # run_models image list: every window frame, block-hash order (a cut stage keeps whole blocks), then the ride
    # latency frames (first in the list of ride entries, as run_models.py takes them)
    images = sorted((dict(id=iid, dataset=r['dataset'], split=r['split'], scenario=r['scenario'], file='img/' + iid + '.jpg',
                          order=f'0_{okey(r["block"])}_{r["frame"]:08d}') for iid, r in frames.items()),
                    key=lambda r: r['order'])
    ride = [r for r in jload(os.path.join(DATA, 'frozen_images.json')) if r['dataset'] == 'ride'][:N_LAT_RIDE]
    images += [dict(id=r['id'], dataset='ride', split='insample', scenario='ride', file=r['file'], order='1_' + okey(r['id']))
               for r in ride]                              # frozen order, as the frozen latency block used them
    with open(os.path.join(MAN, 'images.json'), 'w', encoding='utf-8') as fh:
        json.dump(images, fh, indent=0)                    # list order is the processing order: not key-sorted
    jdump(probes, os.path.join(MAN, 'probes.json'))
    jdump(gt, os.path.join(MAN, 'gt.json'))
    jdump(corr_all, os.path.join(MAN, 'corr.json'))
    with open(os.path.join(MAN, 'MANIFEST.sha256'), 'w', encoding='utf-8') as fh:
        for n in ('frames.json', 'windows.json', 'images.json', 'probes.json', 'gt.json', 'corr.json'):
            fh.write(f'{sha(os.path.join(MAN, n))} *{n}\n')
    print('images', Counter((r['dataset'], r['split']) for r in images))
    print('scored gt', Counter((g['dataset'], g['split'], g['prev_scored'] or g['pilot_seen_orig']) for g in gt.values()))
    print('probes', Counter((p['dataset'], p['split'], p['kind']) for p in probes))
    nper = Counter()
    for g in gt.values():
        for o in g['objects']:
            if o['group'] == 'person' and not o['truncated'] and 14 <= o['h_px'] < 30:
                nper[(g['dataset'], g['split'], g['prev_scored'] or g['pilot_seen_orig'])] += 1
    print('persons 14-30 px (dataset, split, previously scored)', dict(nper))


if __name__ == '__main__':
    {'select': select, 'prep': prep, 'gt': build_gt}[sys.argv[1]]()
