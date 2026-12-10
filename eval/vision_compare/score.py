"""Step (d): compute the pre-registered metrics (eval/out/vision_compare_prereg.md section 5) from the server outputs.

    python eval/vision_compare/score.py --outputs <dir with *.jsonl from the server> --report <dir for score.md/json>
                                        [--dry-run]
Thresholds are fitted on split 'fit' only (rules in section 6) and applied unchanged to 'test'. The baseline
(Mask2Former Swin-L Vistas) is read from the cached label PNGs named in images.json. The ride is in-sample only.
Python 3.8, numpy, opencv, pillow. Writes UTF-8.
"""
import argparse, json, math, os
from collections import defaultdict

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
MAN = os.path.join(HERE, 'manifest')
H, W = 720, 1280

# ---------------- pre-registered constants (do not change after the freeze; see prereg section 6)
BINS = [(0, 14), (14, 30), (30, 60), (60, 120), (120, 1e9)]
BIN_NAMES = ['<14', '14-30', '30-60', '60-120', '120+']
RANGE_BANDS = [(0, 100), (100, 200), (200, 400), (400, 1e9)]
BAND_NAMES = ['0-100', '100-200', '200-400', '400+']
IOU_HIT = 0.3
ROW_TOL_FRAC, ROW_TOL_MIN = 0.25, 3.0
SEG_ROW_FRAC = 0.5            # segmenter hit: class pixels on >= 50 % of the box rows
MIN_DET_H = 8                 # detections/blobs shorter than this are ignored everywhere
FD_EXCL_M = 30.0
NMS_IOU = 0.5
GRID = [round(0.05 * k, 2) for k in range(1, 20)]
FD_MARGIN = 0.5               # per 100 frames
CLEAR_MAX = 0.05              # depth / VLM false rate on fit clear probes
DEPTH_MAX_Z = 150.0
N_BOOT, SEED = 2000, 0
SMALL_N = 30
PROBE_ROW_LO, PROBE_ROW_HI = 0.35, 0.25

# Mapillary Vistas ids (copied from solution/camera.py BACKGROUND / PERSONS / RAIL)
V_BACKGROUND = {2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 23, 24, 25, 26, 27, 28, 29, 30, 31, 36, 41,
                43, 63, 64}
V_PERSON, V_RAIL = {19, 20, 21, 22}, 12
PERSON_LABELS = {'person', 'child'}
VEHICLE_LABELS = {'car', 'truck', 'bus', 'bicycle', 'motorcycle'}
ANIMAL_LABELS = {'animal', 'dog', 'cat', 'horse', 'sheep', 'cow', 'bird', 'bear', 'elephant', 'zebra', 'giraffe'}
DETECTORS = [('rtdetr', 'dets'), ('rtdetr', 'dets_hi'), ('rtdetr18', 'dets'), ('rtdetr18', 'dets_hi'), ('owlv2', 'dets'),
             ('gdino', 'dets')]
GROUPS = ('person', 'objq', 'any')   # objq = every non-person label (open-vocabulary object queries reported apart)
SEGMENTERS = ['m2f', 'oneformer']
VLMS = ['vlm_smol', 'vlm_qwen25', 'vlm_qwen2']


def jl(path):
    out = {}
    if os.path.exists(path):
        for line in open(path, encoding='utf-8'):
            line = line.strip()
            if line:
                r = json.loads(line)
                out[r['id']] = r
    return out


def wilson(k, n, z=1.96):
    if n == 0:
        return (float('nan'), float('nan'))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def fmt(k, n):
    if n == 0:
        return 'n/a (n=0)'
    lo, hi = wilson(k, n)
    tag = ' [small n]' if n < SMALL_N else ''
    return f'{k / n:.2f} ({lo:.2f}-{hi:.2f}, n={n}){tag}'


def iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    i = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i
    return i / u if u > 0 else 0.0


def box_match(d, g):
    """detection d matches GT box g: IoU >= 0.3, or foot row within tolerance and foot column inside g."""
    if iou(d, g) >= IOU_HIT:
        return True
    hg = g[3] - g[1]
    tol = max(ROW_TOL_MIN, ROW_TOL_FRAC * hg)
    cx = (d[0] + d[2]) / 2
    return abs(d[3] - g[3]) <= tol and g[0] <= cx <= g[2]


def excuse_match(d, g):
    if iou(d, g) >= 0.1:
        return True
    w, h = g[2] - g[0], g[3] - g[1]
    cx = (d[0] + d[2]) / 2
    return g[0] - 0.25 * w <= cx <= g[2] + 0.25 * w and g[1] <= d[3] <= g[3] + 0.25 * h


def nms(dets):
    dets = sorted(dets, key=lambda r: -r[1])
    keep = []
    for d in dets:
        if all(iou(d[2], k[2]) < NMS_IOU for k in keep):
            keep.append(d)
    return keep


def bin_of(h):
    for (lo, hi), n in zip(BINS, BIN_NAMES):
        if lo <= h < hi:
            return n
    return None


def band_of(z):
    for (lo, hi), n in zip(RANGE_BANDS, BAND_NAMES):
        if lo <= z < hi:
            return n
    return None


class Corr:
    def __init__(self, rows):
        self.ok = bool(rows)
        if self.ok:
            a = np.array(rows, float)
            self.v, self.u, self.hw, self.z = a[:, 0], a[:, 1], a[:, 2], a[:, 3]

    def at(self, v):
        if not self.ok:
            return None
        i = int(np.argmin(np.abs(self.v - v)))
        if abs(self.v[i] - v) > 1.5:
            return None
        return self.u[i], self.hw[i], self.z[i]

    def foot_in(self, box):
        c = self.at(min(H - 1, box[3]))
        if c is None:
            return None
        u, hw, z = c
        return z if abs((box[0] + box[2]) / 2 - u) <= hw else None


# ---------------- per-image "detections" of every model: list of (group_labels_set_name, score, box)
def det_groups(label):
    g = {'any'}
    if label in PERSON_LABELS:
        g.add('person')
    else:
        g.add('objq')
    if label in VEHICLE_LABELS:
        g.add('vehicle')
    if label in ANIMAL_LABELS:
        g.add('animal')
    return g


def seg_blobs(lab, person_ids, thing_lut):
    out = []
    for grp, m in (('person', np.isin(lab, list(person_ids))), ('any', thing_lut[lab])):
        n, cc, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
        for k in range(1, n):
            x, y, w, h, a = st[k]
            if h >= MIN_DET_H:
                gs = {'any', 'person'} if grp == 'person' else {'any'}
                out.append((gs, 1.0, [float(x), float(y), float(x + w), float(y + h)]))
    return out


def seg_hit(lab, box, ids_lut):
    x0, y0, x1, y1 = [int(round(q)) for q in box]
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return False, 0.0
    sub = ids_lut[lab[y0:y1, x0:x1]]
    return bool(sub.any(1).mean() >= SEG_ROW_FRAC), float(sub.mean())


# ---------------- depth plane residual (model E)
def depth_q(rec, out_dir, base_lab, corr):
    """per-pixel standing score q at full resolution (None if no plane): disparity d = a v + b fitted on the
    baseline's Rail Track pixels inside the corridor with Z <= 150 m; q = (d - (a v + b)) / (a (v_foot - v)) is
    evaluated per box, so this returns (d_full, a, b)."""
    p = os.path.join(out_dir, rec['png'])
    if not os.path.exists(p) or base_lab is None or not corr.ok:
        return None
    q16 = np.array(Image.open(p)).astype(np.float32)
    d = q16 / 65535.0 * (rec['max'] - rec['min']) + rec['min']
    d = cv2.resize(d, (W, H), interpolation=cv2.INTER_LINEAR)
    rows = corr.v[corr.z <= DEPTH_MAX_Z].astype(int)
    if len(rows) < 20:
        return None
    m = np.zeros((H, W), bool)
    m[rows] = True
    m &= (base_lab == V_RAIL)
    vv, uu = np.nonzero(m)
    if len(vv) < 200:
        return None
    y = d[vv, uu]
    A = np.c_[vv, np.ones_like(vv)].astype(np.float64)
    keep = np.ones(len(vv), bool)
    for _ in range(2):
        a, b = np.linalg.lstsq(A[keep], y[keep], rcond=None)[0]
        r = y - (a * vv + b)
        mad = np.median(np.abs(r[keep])) + 1e-9
        keep = np.abs(r) <= 3 * 1.4826 * mad
    if a <= 0:
        return None
    return d, a, b


def depth_stand_frac(dq, box):
    """share of the box pixels (rows y0 .. y1 - 0.2 h) with q >= 0.5."""
    if dq is None:
        return None
    d, a, b = dq
    x0, y0, x1, y1 = box
    hh = y1 - y0
    r0, r1 = int(max(0, round(y0))), int(min(H, round(y1 - 0.2 * hh)))
    c0, c1 = int(max(0, round(x0))), int(min(W, round(x1)))
    if r1 <= r0 or c1 <= c0:
        return None
    vs = np.arange(r0, r1)[:, None].astype(np.float32)
    q = (d[r0:r1, c0:c1] - (a * vs + b)) / (a * np.maximum(y1 - vs, 1.0))
    return float((q >= 0.5).mean())


# ---------------- main scoring
def load_all(outputs):
    images = json.load(open(os.path.join(MAN, 'images.json'), encoding='utf-8'))
    probes = json.load(open(os.path.join(MAN, 'probes.json'), encoding='utf-8'))
    gt = json.load(open(os.path.join(MAN, 'gt.json'), encoding='utf-8'))
    outs = {}
    for name in ('rtdetr', 'rtdetr18', 'owlv2', 'gdino', 'oneformer', 'depth') + tuple(VLMS):
        outs[name] = jl(os.path.join(outputs, name + '.jsonl'))
    return images, probes, gt, outs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--outputs', required=True)
    ap.add_argument('--report', required=True)
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--include-pilot', action='store_true',
                    help='secondary report: keep test images that carried a CPU-pilot probe (primary: excluded)')
    ap.add_argument('--exclude-pilot-scenes', action='store_true',
                    help='secondary report: drop every test image of a scenario/sequence the pilot touched (audit UA4)')
    a = ap.parse_args()
    os.makedirs(a.report, exist_ok=True)
    images, probes, gt, outs = load_all(a.outputs)
    if not a.include_pilot:                       # prereg section 3: pilot-seen test images leave the held-out split
        for iid, g in gt.items():
            if g['split'] == 'test' and (g.get('pilot_seen') or (a.exclude_pilot_scenes and g.get('pilot_scene'))):
                g['split'] = 'test_pilot_seen'
        for p in probes:
            if gt.get(p['image'], {}).get('split') == 'test_pilot_seen':
                p['split'] = 'test_pilot_seen'
    v_thing = np.ones(256, bool); v_thing[list(V_BACKGROUND)] = False
    v_person = np.zeros(256, bool); v_person[list(V_PERSON)] = True
    v_rail = np.zeros(256, bool); v_rail[V_RAIL] = True
    of_path = os.path.join(a.outputs, 'oneformer_id2label.json')
    of_lab = json.load(open(of_path, encoding='utf-8')) if os.path.exists(of_path) else {}
    o_thing = np.zeros(256, bool); o_person = np.zeros(256, bool); o_rail = np.zeros(256, bool)
    for k, v in of_lab.items():
        k = int(k)
        o_thing[k] = k < 80                       # COCO panoptic: ids 0-79 things, 80-132 stuff
        o_person[k] = v == 'person'
        o_rail[k] = v == 'railroad'

    # ------------------------------------------------ per-image pass: collect hits, FD candidates, probe hits
    cues = []                                     # (model, variant) names of detector-like cues
    for m, v in DETECTORS:
        if outs[m]:
            cues.append(f'{m}:{v}')
    seg_present = {'m2f': True, 'oneformer': bool(outs['oneformer'])}
    for s in SEGMENTERS:
        if seg_present[s]:
            cues.append(s)
    gt_rows = []          # one per GT box: dict with dataset/split/scenario/group/bin/onc/Z + per-cue scores
    fd_rows = []          # one per corridor detection: cue, split, dataset, scenario, image, group set, score, band, excused
    frames = defaultdict(int)   # (dataset, split) -> frames with a corridor
    probe_rows = []
    img_by_id = {r['id']: r for r in images}
    probes_by_img = defaultdict(list)
    for p in probes:
        probes_by_img[p['image']].append(p)
    present_ids = set()
    for name in ('rtdetr', 'rtdetr18', 'owlv2', 'gdino', 'oneformer', 'depth'):
        present_ids |= set(outs[name])
    n_img = 0
    for r in images:
        iid = r['id']
        g = gt.get(iid)
        if g is None:
            continue                               # synthetic: robustness outputs only, not scored here
        n_img += 1
        if n_img % 200 == 0:
            print('images scored', n_img, flush=True)
        corr = Corr(g['corridor'])
        if corr.ok:
            frames[(g['dataset'], g['split'])] += 1
        base_lab = None
        if r.get('seg') and os.path.exists(os.path.join(ROOT, r['seg'])):
            base_lab = np.array(Image.open(os.path.join(ROOT, r['seg'])))
        of_lab_img = None
        if iid in outs['oneformer'] and os.path.exists(os.path.join(a.outputs, outs['oneformer'][iid]['png'])):
            of_lab_img = np.array(Image.open(os.path.join(a.outputs, outs['oneformer'][iid]['png'])))
        dets = {}
        for m, v in DETECTORS:
            if iid in outs[m]:
                dets[f'{m}:{v}'] = [(det_groups(l), s, b) for l, s, b in outs[m][iid].get(v, [])
                                    if b[3] - b[1] >= MIN_DET_H]
        if base_lab is not None:
            dets['m2f'] = seg_blobs(base_lab, V_PERSON, v_thing)
        if of_lab_img is not None:
            dets['oneformer'] = seg_blobs(of_lab_img, [k for k in range(256) if o_person[k]], o_thing)
        dq = depth_q(outs['depth'][iid], a.outputs, base_lab, corr) if iid in outs['depth'] else None
        # GT boxes
        for o in g['objects']:
            if o['truncated']:
                continue
            row = dict(image=iid, dataset=g['dataset'], split=g['split'], scenario=r['scenario'], group=o['group'],
                       bin=bin_of(o['h_px']), Z=o['Z'], onc=o['lat'] is not None and abs(o['lat']) <= 2.5, sc={})
            for c, dl in dets.items():
                if c in SEGMENTERS:
                    lab = base_lab if c == 'm2f' else of_lab_img
                    plut = v_person if c == 'm2f' else o_person
                    tlut = v_thing if c == 'm2f' else o_thing
                    rlut = v_rail if c == 'm2f' else o_rail
                    hp, _ = seg_hit(lab, o['box'], plut)
                    ht, _ = seg_hit(lab, o['box'], tlut)
                    _, leak = seg_hit(lab, o['box'], rlut)
                    row['sc'][c] = {'person': 1.0 if hp else 0.0, 'any': 1.0 if ht else 0.0, 'objq': 1.0 if ht else 0.0, 'leak': leak}
                else:
                    best = {'person': 0.0, 'objq': 0.0, 'any': 0.0, 'vehicle': 0.0, 'animal': 0.0}
                    for gs, s, b in dl:
                        if s > max(best[k] for k in gs if k in best) and box_match(b, o['box']):
                            for k in gs:
                                if k in best:
                                    best[k] = max(best[k], s)
                    row['sc'][c] = best
            if dq is not None and o['Z'] is not None and o['Z'] <= DEPTH_MAX_Z:
                sf = depth_stand_frac(dq, o['box'])
                if sf is not None:
                    row['sc']['depth'] = {'any': sf, 'leak': 1.0 - sf}
            gt_rows.append(row)
        # false detections in the corridor
        hz = [o['Z'] for o in g['objects'] if o['Z'] is not None and o['group'] in ('person', 'vehicle', 'animal', 'object', 'train')]
        hz += g.get('hazard_Z', [])
        if g['dataset'] == 'ride':
            hz += [z for z in g['ride_Z'].values() if z > 0]
        if corr.ok:
            for c, dl in dets.items():
                for grp in GROUPS:
                    dd = nms([d for d in dl if grp in d[0] or (grp == 'objq' and c in SEGMENTERS)])
                    for gs, s, b in dd:
                        z = corr.foot_in(b)
                        if z is None:
                            continue
                        exc = any(excuse_match(b, e) for e in g['excuse']) or any(abs(z - zz) <= FD_EXCL_M for zz in hz)
                        fd_rows.append(dict(cue=c, grp=grp, split=g['split'], dataset=g['dataset'], scenario=r['scenario'],
                                            image=iid, score=s, band=band_of(z), excused=exc, box=b))
        # probes: every frame cue, depth and (later) VLM
        for p in probes_by_img.get(iid, []):
            pr = dict(id=p['id'], kind=p['kind'], dataset=p['dataset'], split=p['split'], group=p.get('group'),
                      bin=bin_of(p['obj_px_h']) if p.get('obj_px_h') else None, contaminated=bool(p.get('contaminated')),
                      sc={})
            x0, y0, x1, y1 = p['box']
            hgt = y1 - y0
            for c, dl in dets.items():
                best = {'person': 0.0, 'objq': 0.0, 'any': 0.0}
                for gs, s, b in dl:
                    cx = (b[0] + b[2]) / 2
                    if x0 <= cx <= x1 and y1 - PROBE_ROW_LO * hgt <= b[3] <= y1 + PROBE_ROW_HI * hgt:
                        for k in GROUPS:
                            if k in gs:
                                best[k] = max(best[k], s)
                pr['sc'][c] = best
            if dq is not None and p['Z'] <= DEPTH_MAX_Z:
                sf = depth_stand_frac(dq, p.get('gt_box') or p['box'])
                if sf is not None:
                    pr['sc']['depth'] = {'any': sf}
            for vm in VLMS:
                if p['id'] in outs[vm]:
                    o = outs[vm][p['id']]
                    pr['sc'][vm] = {'q1': o['q1']['p_yes'], 'q2': o['q2']['p_yes']}
            probe_rows.append(pr)

    # VLM probes whose image had no frame-model output are already covered (probe loop runs for every GT image)
    rep = Report(a, cues, gt_rows, fd_rows, frames, probe_rows, outs)
    rep.run()


class Report:
    def __init__(self, a, cues, gt_rows, fd_rows, frames, probe_rows, outs):
        self.a, self.cues, self.gt, self.fd, self.frames, self.pr, self.outs = a, cues, gt_rows, fd_rows, frames, probe_rows, outs
        self.L = []
        self.J = dict(thresholds={}, pass_marks={}, dry_run=a.dry_run)
        self.vlms = [v for v in VLMS if outs[v]]

    # helpers
    def hit(self, row, cue, grp, thr):
        s = row['sc'].get(cue)
        return s is not None and s.get(grp, 0.0) >= thr

    def fd_rate(self, cue, grp, thr, split, band, datasets=('railgoerl24', 'osdar23')):
        if not hasattr(self, '_fdi'):
            self._fdi = defaultdict(list)
            for d in self.fd:
                if not d['excused']:
                    self._fdi[(d['cue'], d['grp'], d['split'], d['band'], d['dataset'])].append(d['score'])
            self._fdi = {k: np.array(v) for k, v in self._fdi.items()}
        n = sum(int((self._fdi.get((cue, grp, split, band, ds), np.zeros(0)) >= thr).sum()) for ds in datasets)
        fr = sum(self.frames[(ds, split)] for ds in datasets)
        return 100.0 * n / fr if fr else float('nan')

    def fit_threshold(self, cue, grp):
        if cue in SEGMENTERS:
            return 1.0
        base, bg = 'm2f', ('any' if grp == 'objq' else grp)
        for t in GRID:
            ok = all(self.fd_rate(cue, grp, t, 'fit', b) <= self.fd_rate(base, bg, 1.0, 'fit', b) + FD_MARGIN
                     for b in BAND_NAMES[:3])
            if ok:
                return t
        return None

    def run(self):
        L = self.L
        L.append('# Vision-model comparison: scores' + (' -- DRY RUN ON FAKE OUTPUTS (numbers mean nothing)' if self.a.dry_run else ''))
        L.append('')
        L.append('Generated by eval/vision_compare/score.py under the frozen protocol eval/out/vision_compare_prereg.md. '
                 'Thresholds fitted on split "fit" only; "test" is the single held-out evaluation; the ride is in-sample.')
        L.append('')
        L.append('Pilot-seen test images: ' + ('INCLUDED (secondary report)' if self.a.include_pilot else
                 ('excluded by SCENARIO (secondary report, audit UA4)' if self.a.exclude_pilot_scenes else
                  'excluded by image (primary report)')))
        L.append('')
        L.append('Frames with a corridor: ' + ', '.join(f'{k[0]}/{k[1]} {v}' for k, v in sorted(self.frames.items())))
        # thresholds
        thr = {}
        for c in self.cues:
            for grp in GROUPS:
                if not (c in SEGMENTERS and grp == 'objq'):          # segmenters have no separate object-query cue
                    thr[(c, grp)] = self.fit_threshold(c, grp)
        for grp_cue in ('depth',):
            ys = [p['sc'][grp_cue]['any'] for p in self.pr if p['split'] == 'fit' and p['kind'] == 'clear' and grp_cue in p['sc']]
            thr[('depth', 'any')] = self.clear_thr(ys)
        for vm in self.vlms:
            for q in ('q1', 'q2'):
                ys = [p['sc'][vm][q] for p in self.pr if p['split'] == 'fit' and p['kind'] == 'clear' and vm in p['sc']]
                thr[(vm, q)] = self.clear_thr(ys)
        self.thr = thr
        L += ['', '## 1. Thresholds fitted on the fit split (section 6 rules)', '', '| cue | group | threshold |', '|---|---|---|']
        for (c, g), t in sorted(thr.items()):
            L.append(f'| {c} | {g} | {"none meets the rule" if t is None else t} |')
            self.J['thresholds'][f'{c}|{g}'] = t
        for split in ('test', 'fit'):
            self.recall_tables(split)
        self.fd_tables()
        self.leak_tables()
        self.probe_tables()
        self.phi_table()
        self.latency_table()
        self.pass_marks()
        self.ride_tables()
        open(os.path.join(self.a.report, 'score.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
        json.dump(self.J, open(os.path.join(self.a.report, 'score.json'), 'w', encoding='utf-8'), indent=1, default=str)
        print('\n'.join(L))

    @staticmethod
    def clear_thr(ys):
        if not ys:
            return None
        for t in GRID:
            if np.mean(np.array(ys) >= t) <= CLEAR_MAX:
                return t
        return None

    def cue_list(self):
        return [(c, g) for c in self.cues for g in ('person', 'any')]

    def recall_tables(self, split):
        L = self.L
        for ds in ('railgoerl24', 'osdar23'):
            rows = [r for r in self.gt if r['split'] == split and r['dataset'] == ds and r['group'] == 'person']
            L += ['', f'## 2. Person recall by box height, {ds}, split {split} (any lateral position; Wilson 95 %)', '',
                  '| cue | ' + ' | '.join(BIN_NAMES) + ' |', '|---|' + '---|' * len(BIN_NAMES)]
            for c in self.cues:
                t = self.thr.get((c, 'person'))
                if t is None:
                    L.append(f'| {c} | ' + ' | '.join('no threshold' for _ in BIN_NAMES) + ' |')
                    continue
                cells = []
                for b in BIN_NAMES:
                    rr = [r for r in rows if r['bin'] == b and c in r['sc']]
                    cells.append(fmt(sum(self.hit(r, c, 'person', t) for r in rr), len(rr)))
                L.append(f'| {c} @ {t} | ' + ' | '.join(cells) + ' |')
        # vehicles / animals (OSDaR23) and obstacles on the corridor
        for title, sel in [('Vehicle/animal recall (OSDaR23, class-agnostic "any" cue)',
                            lambda r: r['dataset'] == 'osdar23' and r['group'] in ('vehicle', 'animal')),
                           ('Obstacle-on-corridor recall (non-person objects, |lat| <= 2.5 m)',
                            lambda r: r['group'] in ('object', 'vehicle', 'animal') and r['onc'])]:
            rows = [r for r in self.gt if r['split'] == split and sel(r)]
            L += ['', f'## 3. {title}, split {split}', '', '| cue | all | ' + ' | '.join(BIN_NAMES) + ' |',
                  '|---|---|' + '---|' * len(BIN_NAMES)]
            for c, g in [(c, g) for c in self.cues for g in ('any', 'objq')] + [('depth', 'any')]:
                t = self.thr.get((c, g))
                if t is None:
                    continue
                rr = [r for r in rows if c in r['sc']]
                cells = [fmt(sum(self.hit(r, c, g, t) for r in rr), len(rr))]
                for b in BIN_NAMES:
                    rb = [r for r in rr if r['bin'] == b]
                    cells.append(fmt(sum(self.hit(r, c, g, t) for r in rb), len(rb)))
                note = ' (Z <= 150 m only)' if c == 'depth' else ''
                L.append(f'| {c}:{g} @ {t}{note} | ' + ' | '.join(cells) + ' |')
            L.append('')
            L.append('RailGoerl24 "objects on the track" are annotated as bicycles, a COCO class: a detector hit on them shows '
                     'it finds bicycles, not that it finds unknown objects (prereg section 5, metric 3).')

    def fd_tables(self):
        L = self.L
        for split in ('fit', 'test'):
            L += ['', f'## 4. False detections on the clear corridor per 100 frames, split {split} (external data pooled)', '',
                  '| cue | group | thr | ' + ' | '.join(BAND_NAMES) + ' |', '|---|---|---|' + '---|' * len(BAND_NAMES)]
            for c in self.cues:
                for g in GROUPS:
                    t = self.thr.get((c, g))
                    if t is None:
                        continue
                    L.append(f'| {c} | {g} | {t} | ' + ' | '.join(f'{self.fd_rate(c, g, t, split, b):.2f}' for b in BAND_NAMES) + ' |')
            for c in ['depth'] + self.vlms:
                pass
        L += ['', 'Depth and VLM false alarms are measured on clear-corridor probes (section 5 below).']

    def leak_tables(self):
        L = self.L
        L += ['', '## 5. Rail-label leakage onto obstacles (mean share of the box labelled rail / kept as ground plane)', '',
              '| cue | split | non-person objects on corridor | persons |', '|---|---|---|---|']
        for c in [x for x in self.cues if x in SEGMENTERS] + ['depth']:
            for split in ('fit', 'test'):
                vals = []
                for sel in (lambda r: r['group'] in ('object', 'vehicle', 'animal') and r['onc'], lambda r: r['group'] == 'person'):
                    xs = [r['sc'][c]['leak'] for r in self.gt if r['split'] == split and sel(r) and c in r['sc']]
                    vals.append(f'{np.mean(xs):.2f} (n={len(xs)})' if xs else 'n/a')
                L.append(f'| {c} | {split} | ' + ' | '.join(vals) + ' |')

    def probe_tables(self):
        L = self.L
        cols = [(c, g) for g in GROUPS for c in self.cues] + [('depth', 'any')] + \
               [(v, q) for v in self.vlms for q in ('q1', 'q2')]
        for split in ('fit', 'test'):
            L += ['', f'## 6. Probe hit / yes rates, split {split} (hazard: higher is better; clear and structure: lower is better)', '',
                  '| cue | thr | hazard persons | hazard objects | clear corridor | structures (turnout/signal/pole) |', '|---|---|---|---|---|---|']
            for c, g in cols:
                t = self.thr.get((c, g))
                if t is None:
                    continue
                cells = []
                for sel in (lambda p: p['kind'] == 'hazard' and p['group'] == 'person',
                            lambda p: p['kind'] == 'hazard' and p['group'] != 'person',
                            lambda p: p['kind'] == 'clear', lambda p: p['kind'] == 'structure'):
                    pp = [p for p in self.pr if p['split'] == split and sel(p) and c in p['sc']]
                    cells.append(fmt(sum(p['sc'][c].get(g, 0.0) >= t for p in pp), len(pp)))
                L.append(f'| {c}:{g} | {t} | ' + ' | '.join(cells) + ' |')
            # persons by bin for VLMs (probe based)
            if self.vlms:
                L += ['', f'VLM yes-rate on person hazard probes by height, split {split}:', '',
                      '| cue | ' + ' | '.join(BIN_NAMES[1:]) + ' |', '|---|' + '---|' * 4]
                for v in self.vlms:
                    for q in ('q1', 'q2'):
                        t = self.thr.get((v, q))
                        if t is None:
                            continue
                        cells = []
                        for b in BIN_NAMES[1:]:
                            pp = [p for p in self.pr if p['split'] == split and p['kind'] == 'hazard' and p['group'] == 'person'
                                  and p['bin'] == b and v in p['sc']]
                            cells.append(fmt(sum(p['sc'][v][q] >= t for p in pp), len(pp)))
                        L.append(f'| {v}:{q} @ {t} | ' + ' | '.join(cells) + ' |')

    def phi_table(self):
        L = self.L
        L += ['', '## 7. Correlation with the baseline on the fit split (person boxes, M2F person cue vs candidate)', '',
              '| cue | both | base only | cand only | neither | phi |', '|---|---|---|---|---|---|']
        rows = [r for r in self.gt if r['split'] == 'fit' and r['group'] == 'person' and 'm2f' in r['sc']]
        for c in self.cues:
            if c == 'm2f':
                continue
            t = self.thr.get((c, 'person'))
            if t is None:
                continue
            rr = [r for r in rows if c in r['sc']]
            n11 = sum(self.hit(r, 'm2f', 'person', 1.0) and self.hit(r, c, 'person', t) for r in rr)
            n10 = sum(self.hit(r, 'm2f', 'person', 1.0) and not self.hit(r, c, 'person', t) for r in rr)
            n01 = sum(not self.hit(r, 'm2f', 'person', 1.0) and self.hit(r, c, 'person', t) for r in rr)
            n00 = len(rr) - n11 - n10 - n01
            den = math.sqrt(max(1e-12, (n11 + n10) * (n01 + n00) * (n11 + n01) * (n10 + n00)))
            phi = (n11 * n00 - n10 * n01) / den if den > 1e-6 else float('nan')
            self.J.setdefault('phi', {})[c] = phi
            L.append(f'| {c} | {n11} | {n10} | {n01} | {n00} | {phi:.2f} |')

    def latency_table(self):
        L = self.L
        L += ['', '## 8. Latency on the T4 (ms; first 5 latency frames dropped)', '',
              '| model | dtype | alone median | alone p95 | M2F full p95 | M2F crop p95 | M2F crop + model p95 |', '|---|---|---|---|---|---|---|']
        self.lat = {}
        for name in ('rtdetr', 'rtdetr18', 'owlv2', 'gdino', 'oneformer', 'depth'):
            p = os.path.join(self.a.outputs, name + '_lat.jsonl')
            if not os.path.exists(p):
                continue
            rows = [json.loads(x) for x in open(p, encoding='utf-8') if x.strip()][5:]
            if not rows:
                continue
            q = lambda k, pc: 1000 * float(np.percentile([r[k] for r in rows], pc))
            meta = self._meta(name)
            self.lat[name] = dict(alone_med=q('model', 50), alone_p95=q('model', 95), pair_p95=q('pair', 95), m2f_crop_p95=q('m2f_crop', 95))
            L.append(f'| {name} | {meta.get("dtype", "?")} | {q("model", 50):.0f} | {q("model", 95):.0f} | {q("m2f_full", 95):.0f} | '
                     f'{q("m2f_crop", 95):.0f} | {q("pair", 95):.0f} |')
        for v in self.vlms:
            xs = [o['q1']['sec'] for o in self.outs[v].values()][5:]
            if xs:
                self.lat[v] = dict(q1_med=1000 * float(np.median(xs)), q1_p95=1000 * float(np.percentile(xs, 95)))
                L.append(f'| {v} (per probe, one question) | {self._meta(v).get("dtype", "?")} | {self.lat[v]["q1_med"]:.0f} | '
                         f'{self.lat[v]["q1_p95"]:.0f} | - | - | - |')
        self.J['latency_ms'] = self.lat

    def _meta(self, name):
        p = os.path.join(self.a.outputs, name + '.meta.json')
        return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}

    def boot_diff(self, rows, f_base, f_ens):
        """paired cluster bootstrap (clusters = scenario / sequence) of recall(ens) - recall(base)."""
        cl = defaultdict(list)
        for r in rows:
            cl[r['scenario']].append((f_base(r), f_ens(r)))
        keys = sorted(cl)
        if not keys:
            return float('nan'), float('nan')
        rng = np.random.default_rng(SEED)
        arr = [np.array(cl[k], float) for k in keys]
        ds = []
        for _ in range(N_BOOT):
            pick = rng.integers(0, len(keys), len(keys))
            s = np.concatenate([arr[i] for i in pick])
            ds.append(s[:, 1].mean() - s[:, 0].mean())
        return float(np.percentile(ds, 2.5)), float(np.percentile(ds, 97.5))

    def ens_fd(self, cue, grp, t, split, band):
        """OR-ensemble false detections: baseline blobs plus candidate boxes not overlapping a baseline blob (IoU >= 0.3)."""
        base = [d for d in self.fd if d['cue'] == 'm2f' and d['grp'] == grp and d['split'] == split and d['band'] == band
                and not d['excused'] and d['dataset'] != 'ride']
        cand = [d for d in self.fd if d['cue'] == cue and d['grp'] == grp and d['split'] == split and d['band'] == band
                and not d['excused'] and d['score'] >= t and d['dataset'] != 'ride']
        by_img = defaultdict(list)
        for d in base:
            by_img[d['image']].append(d['box'])
        extra = sum(1 for d in cand if not any(iou(d['box'], b) >= 0.3 for b in by_img[d['image']]))
        fr = self.frames[('railgoerl24', split)] + self.frames[('osdar23', split)]
        return 100.0 * (len(base) + extra) / fr if fr else float('nan')

    def pass_marks(self):
        L = self.L
        L += ['', '## 9. Pass marks on the test split (prereg section 7)', '']
        P = self.J['pass_marks']
        rg_small = [r for r in self.gt if r['split'] == 'test' and r['dataset'] == 'railgoerl24' and r['group'] == 'person'
                    and r['bin'] == '14-30' and 'm2f' in r['sc']]
        obj = [r for r in self.gt if r['split'] == 'test' and r['group'] in ('object', 'vehicle', 'animal') and r['onc']
               and 'm2f' in r['sc']]
        bh = lambda r: self.hit(r, 'm2f', 'person', 1.0)
        bt = lambda r: self.hit(r, 'm2f', 'any', 1.0)
        base_small = np.mean([bh(r) for r in rg_small]) if rg_small else float('nan')
        base_obj = np.mean([bt(r) for r in obj]) if obj else float('nan')
        L.append(f'Baseline on test: RailGoerl24 persons 14-30 px {fmt(sum(bh(r) for r in rg_small), len(rg_small))}; '
                 f'obstacles on corridor {fmt(sum(bt(r) for r in obj), len(obj))}.')
        L += ['', '| candidate | P1 small persons (ens >= base+0.15, CI low > 0) | P2 obstacles (ens >= 0.50 and >= base+0.15, CI low > 0) | '
              'P3 FD (ens <= base+0.5 /100 fr, bands < 400 m) | P4 latency (M2F crop + cand p95 <= 220 ms) | verdict |',
              '|---|---|---|---|---|---|']
        for c in self.cues + ['depth']:
            if c == 'm2f':
                continue
            tp, ta = self.thr.get((c, 'person')), self.thr.get((c, 'any'))
            res = {}
            if tp is not None and c != 'depth':
                rr = [r for r in rg_small if c in r['sc']]
                ens = lambda r: bh(r) or self.hit(r, c, 'person', tp)
                rec = np.mean([ens(r) for r in rr]) if rr else float('nan')
                lo, hi = self.boot_diff(rr, bh, ens)
                b0 = np.mean([bh(r) for r in rr]) if rr else float('nan')
                res['P1'] = (len(rr) >= SMALL_N and rec >= b0 + 0.15 and lo > 0, f'{rec:.2f} vs {b0:.2f}, diff CI {lo:+.2f}..{hi:+.2f}, n={len(rr)}')
            else:
                res['P1'] = (False, 'n/a')
            if ta is not None:
                rr = [r for r in obj if c in r['sc'] or c == 'depth']
                ens = lambda r: bt(r) or self.hit(r, c, 'any', ta)
                rec = np.mean([ens(r) for r in rr]) if rr else float('nan')
                b0 = np.mean([bt(r) for r in rr]) if rr else float('nan')
                rr_f = [dict(r, scenario=r['image']) for r in rr]           # single scenario: frame clusters
                lo, hi = self.boot_diff(rr_f, bt, ens)
                res['P2'] = (len(rr) >= SMALL_N and rec >= 0.5 and rec >= b0 + 0.15 and lo > 0,
                             f'{rec:.2f} vs {b0:.2f}, diff CI {lo:+.2f}..{hi:+.2f}, n={len(rr)}')
            else:
                res['P2'] = (False, 'n/a')
            if c == 'depth':
                pp = [p for p in self.pr if p['split'] == 'test' and p['kind'] == 'clear' and 'depth' in p['sc']]
                k = sum(p['sc']['depth']['any'] >= (ta or 2) for p in pp)
                ok = len(pp) > 0 and wilson(k, len(pp))[1] <= 0.10
                res['P3'] = (ok, f'clear-probe false rate {fmt(k, len(pp))} (upper CI <= 0.10)')
            else:
                okb, txt = True, []
                for grp, t in (('person', tp), ('any', ta)):
                    if t is None:
                        continue
                    for b in BAND_NAMES[:3]:
                        e, b0 = self.ens_fd(c, grp, t, 'test', b), self.fd_rate('m2f', grp, 1.0, 'test', b)
                        okb &= e <= b0 + FD_MARGIN
                        txt.append(f'{grp[0]}{b}: {e:.2f}/{b0:.2f}')
                res['P3'] = (okb, '; '.join(txt))
            name = c.split(':')[0]
            lat = self.lat.get(name, {})
            res['P4'] = (lat.get('pair_p95', 1e9) <= 220, f'{lat.get("pair_p95", float("nan")):.0f} ms')
            verdict = (res['P1'][0] or res['P2'][0]) and res['P3'][0] and res['P4'][0]
            P[c] = {k: dict(ok=bool(v[0]), detail=v[1]) for k, v in res.items()}
            # prereg section 7: the only test obstacle scene (RailGoerl24 Gleis2) was seen by the pilot, so a pass
            # that rests on P2 alone is PROVISIONAL, never PASS
            P[c]['verdict'] = ('PASS' if res['P1'][0] else 'PROVISIONAL (P2 only; obstacle scene seen by the pilot)')                 if verdict else 'FAIL'
            L.append(f'| {c} | ' + ' | '.join(('yes ' if res[k][0] else 'no ') + res[k][1] for k in ('P1', 'P2', 'P3', 'P4')) +
                     f' | {P[c]["verdict"]} |')
        # VLM verifier marks
        L += ['', '| VLM | V1 clear false-yes <= 0.05 and Wilson upper <= 0.10 | V2 structures answered no >= 0.90 | '
              'V3 hazard yes-rate >= 0.60 | V4 median latency <= 300 ms | verdict |', '|---|---|---|---|---|---|']
        for v in self.vlms:
            t = self.thr.get((v, 'q1'))
            if t is None:
                L.append(f'| {v} | no threshold meets the fit rule | | | | FAIL |')
                P[v] = dict(verdict='FAIL')
                continue
            te = [p for p in self.pr if p['split'] == 'test' and v in p['sc']]
            cl = [p for p in te if p['kind'] == 'clear']
            st = [p for p in te if p['kind'] == 'structure']
            hz = [p for p in te if p['kind'] == 'hazard']
            kc, ks, kh = (sum(p['sc'][v]['q1'] >= t for p in x) for x in (cl, st, hz))
            v1 = bool(cl) and kc / len(cl) <= 0.05 and wilson(kc, len(cl))[1] <= 0.10
            v2 = bool(st) and (len(st) - ks) / len(st) >= 0.90
            v3 = bool(hz) and kh / len(hz) >= 0.60
            v4 = self.lat.get(v, {}).get('q1_med', 1e9) <= 300
            P[v] = dict(V1=v1, V2=v2, V3=v3, V4=v4, verdict='PASS' if (v1 and v2 and v3 and v4) else 'FAIL')
            L.append(f'| {v} @ {t} | {fmt(kc, len(cl))} | no-rate {fmt(len(st) - ks, len(st))} | {fmt(kh, len(hz))} | '
                     f'{self.lat.get(v, {}).get("q1_med", float("nan")):.0f} ms | {P[v]["verdict"]} |')

    def ride_tables(self):
        L = self.L
        L += ['', '## 10. Ride (IN-SAMPLE, hindsight labels; reported, never used to choose)', '',
              '| cue | thr | person_near | person_far | tripod | tripod uncontaminated | clear | FD per 100 frames <400 m |',
              '|---|---|---|---|---|---|---|---|']
        cols = [(c, 'any') for c in self.cues] + [('depth', 'any')] + [(v, 'q1') for v in self.vlms]
        fr = self.frames.get(('ride', 'insample'), 0)
        for c, g in cols:
            t = self.thr.get((c, g))
            if t is None:
                continue
            cells = []
            for sel in (lambda p: p['group'] == 'person_near', lambda p: p['group'] == 'person_far',
                        lambda p: p['group'] == 'tripod', lambda p: p['group'] == 'tripod' and not p['contaminated'],
                        lambda p: p['kind'] == 'ride_clear'):
                pp = [p for p in self.pr if p['kind'] in ('ride_hazard', 'ride_clear') and sel(p) and c in p['sc']]
                cells.append(fmt(sum(p['sc'][c].get(g, 0.0) >= t for p in pp), len(pp)))
            if c in self.cues and fr:
                n = sum(1 for d in self.fd if d['cue'] == c and d['grp'] == g and d['dataset'] == 'ride' and not d['excused']
                        and d['score'] >= t and d['band'] in BAND_NAMES[:3])
                cells.append(f'{100.0 * n / fr:.2f}')
            else:
                cells.append('-')
            L.append(f'| {c}:{g} | {t} | ' + ' | '.join(cells) + ' |')


if __name__ == '__main__':
    main()
