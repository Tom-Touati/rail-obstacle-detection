"""Build the data and images for the vision-comparison explorer (tools/vision_dashboard/index.html).

    python tools/vision_dashboard/build_dashboard.py              # full build (re-scores once, then cached)
    python tools/vision_dashboard/build_dashboard.py --rescore    # force re-running score.py's per-image pass
(images, outlines and depth pictures that already exist are kept, so a rebuild takes ~3 min)

Reads (never writes) the frozen inputs: eval/vision_compare/{score.py, manifest/*.json}, the server outputs in
runs/vision_compare/out/, the image tar eval/vision_compare/dist/vision_compare_pkg.tar and the committed reports
eval/vision_compare/results/score.md / score.json. Everything it writes goes to runs/vision_dash/ (git-ignored):
data.json (index), samples/<id>.json (raw outputs per sample), img/, thumb/, ovl/ (segmentation outlines),
depth/ (colourised disparity), score_rerun/ (score.md produced by the same score.py run, for comparison).

Per-image hits, false detections, probe scores and thresholds are not re-implemented: score.py is imported and its
own per-image pass is run unchanged (Report.run is wrapped only to keep a reference to the report object), so the
dashboard shows exactly what score.py counted. The summary page then re-aggregates these per-sample records in the
browser and compares the result with the committed score.md. evaluate.py is not used.
"""
import argparse, contextlib, io, json, os, pickle, re, shutil, sys, tarfile, time
from collections import Counter, defaultdict

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
VC = os.path.join(ROOT, 'eval', 'vision_compare')
OUTS = os.path.join(ROOT, 'runs', 'vision_compare', 'out')
DST = os.path.join(ROOT, 'runs', 'vision_dash')
TAR = os.path.join(VC, 'dist', 'vision_compare_pkg.tar')
MIN_FREE_GB = 1.0
H, W = 720, 1280

sys.path.insert(0, VC)
import score  # noqa: E402  (frozen; imported, never modified)

# display order and short names of every cue
CUES = ['rtdetr:dets', 'rtdetr:dets_hi', 'rtdetr18:dets', 'rtdetr18:dets_hi', 'owlv2:dets', 'gdino:dets', 'm2f', 'oneformer']
VLMS = list(score.VLMS)
SHORT = {'rtdetr:dets': 'R50', 'rtdetr:dets_hi': 'R50hi', 'rtdetr18:dets': 'R18', 'rtdetr18:dets_hi': 'R18hi',
         'owlv2:dets': 'OWL', 'gdino:dets': 'GDINO', 'm2f': 'M2F', 'oneformer': 'OneF', 'depth': 'Depth',
         'vlm_smol': 'Smol', 'vlm_qwen25': 'Qw2.5', 'vlm_qwen2': 'Qw2'}
CANDIDATES = [c for c in CUES if c != 'm2f']                # baseline = m2f
VOTERS = ['rtdetr:dets', 'rtdetr18:dets', 'owlv2:dets', 'gdino:dets', 'm2f', 'oneformer'] + VLMS
TRUNC_STAGES = ('owlv2', 'vlm_smol')
HAZ_GROUPS = ('person', 'vehicle', 'animal', 'object', 'train')


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def free_gb(path):
    return shutil.disk_usage(path).free / 1e9


def check_space():
    f = free_gb(ROOT)
    if f < MIN_FREE_GB:
        sys.exit(f'STOP: only {f:.2f} GB free on the repo drive (< {MIN_FREE_GB} GB); nothing more written.')
    return f


def wjson(path, obj):
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(obj, fh, separators=(',', ':'), default=lambda x: float(x) if isinstance(x, np.floating) else int(x))


def r3(x):
    return None if x is None else round(float(x), 3)


# ------------------------------------------------------------------ score.py run (cached)
def run_score(rescore):
    cache = os.path.join(DST, 'score_cache.pkl')
    if os.path.exists(cache) and not rescore:
        log('using cached score.py pass', cache)
        return pickle.load(open(cache, 'rb'))
    log('running score.py per-image pass (several minutes) ...')
    cap = {}
    orig = score.Report.run

    def run(self):
        orig(self)
        cap['r'] = self
    score.Report.run = run
    rep_dir = os.path.join(DST, 'score_rerun')
    argv = sys.argv
    sys.argv = ['score.py', '--outputs', OUTS, '--report', rep_dir]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            score.main()
    finally:
        sys.argv = argv
        score.Report.run = orig
    r = cap['r']
    data = dict(cues=r.cues, gt=r.gt, fd=r.fd, pr=r.pr, frames=dict(r.frames), thr=r.thr, lat=r.lat,
                pass_marks=r.J.get('pass_marks'), phi=r.J.get('phi'))
    pickle.dump(data, open(cache, 'wb'))
    return data


# ------------------------------------------------------------------ score.md parsing (reference numbers)
CELL = re.compile(r'^(n/a) \(n=(\d+)\)|^([0-9.]+) \(([0-9.]+)-([0-9.]+), n=(\d+)\)')


def parse_cell(s):
    m = CELL.match(s.strip())
    if not m:
        return None
    if m.group(1):
        return dict(rate=None, n=int(m.group(2)))
    return dict(rate=float(m.group(3)), lo=float(m.group(4)), hi=float(m.group(5)), n=int(m.group(6)))


def parse_score_md(path):
    ref = dict(thresholds={}, recall={}, fd={}, latency={}, probes={}, vlm_marks={}, verdicts={})
    sec = None
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if line.startswith('## '):
            sec = line
            continue
        if not line.startswith('|') or line.startswith('|---'):
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        if sec is None:
            continue
        if sec.startswith('## 1.') and cells[0] != 'cue':
            t = None if cells[2] == 'none meets the rule' else float(cells[2])
            ref['thresholds'][cells[0] + '|' + cells[1]] = t
        m = re.match(r'## 2\. Person recall by box height, (\w+), split (\w+)', sec)
        if m and cells[0] != 'cue':
            cue = cells[0].split(' @ ')[0]
            ref['recall'].setdefault(f'{m.group(1)}|{m.group(2)}', {})[cue] = \
                {b: parse_cell(c) for b, c in zip(score.BIN_NAMES, cells[1:])}
        m = re.match(r'## 4\. False detections .* split (\w+)', sec)
        if m and cells[0] != 'cue':
            ref['fd'].setdefault(m.group(1), {})[cells[0] + '|' + cells[1]] = \
                {b: float(c) if c != 'nan' else None for b, c in zip(score.BAND_NAMES, cells[3:])}
        if sec.startswith('## 8.') and cells[0] != 'model':
            name = cells[0].split(' (')[0]
            nums = [None if c == '-' else float(c) for c in cells[2:]]
            ref['latency'][name] = dict(zip(['alone_med', 'alone_p95', 'm2f_full_p95', 'm2f_crop_p95', 'pair_p95'], nums))
        m = re.match(r'## 6\. Probe hit / yes rates, split (\w+)', sec)
        if m and cells[0] != 'cue' and len(cells) == 6:
            ref['probes'].setdefault(m.group(1), {})[cells[0]] = \
                {k: parse_cell(c) for k, c in zip(['haz_person', 'haz_object', 'clear', 'structure'], cells[2:])}
        if sec.startswith('## 9.') and cells[0] not in ('candidate', 'VLM'):
            ref['verdicts'][cells[0].split(' @ ')[0]] = cells[-1]
    return ref


# ------------------------------------------------------------------ helpers
def box_ok(b):
    return b[2] > b[0] and b[3] > b[1]


def label_problems(objs):
    out = []
    for i, o in enumerate(objs):
        b = o['box']
        if not box_ok(b):
            out.append(f'object k={o.get("k", i)} has zero/negative size {b}')
        if b[0] < -1 or b[1] < -1 or b[2] > W + 1 or b[3] > H + 1 or b[2] < 0 or b[3] < 0 or b[0] > W or b[1] > H:
            out.append(f'object k={o.get("k", i)} box outside the image {b}')
        if o.get('h_px') is not None and abs((b[3] - b[1]) - o['h_px']) > 1.0:
            out.append(f'object k={o.get("k", i)} h_px {o["h_px"]} != box height {b[3] - b[1]:.1f}')
        for j in range(i):
            if score.iou(b, objs[j]['box']) >= 0.9:
                out.append(f'objects k={objs[j].get("k", j)} and k={o.get("k", i)} duplicate (IoU >= 0.9)')
    return out


def touches_border(b):
    return b[0] <= 1 or b[1] <= 1 or b[2] >= W - 1 or b[3] >= H - 1


def outline_png(lab, classes, path):
    """palette PNG with 1-px class outlines (0 = transparent); classes: list of (index, bool LUT)."""
    out = np.zeros(lab.shape, np.uint8)
    for idx, lut in classes:
        m = lut[lab].astype(np.uint8)
        if not m.any():
            continue
        cs, _ = cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(out, cs, -1, int(idx), 2)
    im = Image.fromarray(out, 'P')
    pal = [0, 0, 0, 255, 64, 160, 0, 200, 255, 255, 200, 0, 140, 255, 90] + [0] * (256 * 3 - 15)
    im.putpalette(pal)
    im.save(path, transparency=0, optimize=True)


def blob_summary(lab, person_lut, thing_lut, rail_lut):
    def nblobs(m):
        n, _, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
        return int(sum(1 for k in range(1, n) if st[k][3] >= score.MIN_DET_H))
    return dict(person_blobs=nblobs(person_lut[lab]), thing_blobs=nblobs(thing_lut[lab]),
                rail_px=int(rail_lut[lab].sum()), person_px=int(person_lut[lab].sum()))


# ------------------------------------------------------------------ main build
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rescore', action='store_true')
    ap.add_argument('--limit', type=int, default=0, help='debug: only the first N images get pictures')
    a = ap.parse_args()
    os.makedirs(DST, exist_ok=True)
    log(f'free space {check_space():.2f} GB')
    for sub in ('samples', 'img', 'thumb', 'ovl', 'depth'):
        os.makedirs(os.path.join(DST, sub), exist_ok=True)

    images = json.load(open(os.path.join(VC, 'manifest', 'images.json'), encoding='utf-8'))
    probes = json.load(open(os.path.join(VC, 'manifest', 'probes.json'), encoding='utf-8'))
    gt = json.load(open(os.path.join(VC, 'manifest', 'gt.json'), encoding='utf-8'))
    outs = {n: score.jl(os.path.join(OUTS, n + '.jsonl')) for n in ('rtdetr', 'rtdetr18', 'owlv2', 'gdino', 'oneformer', 'depth') + tuple(VLMS)}
    metas = {}
    for n in outs:
        p = os.path.join(OUTS, n + '.meta.json')
        metas[n] = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    S = run_score(a.rescore)
    thr = S['thr']
    thr_s = {f'{c}|{g}': t for (c, g), t in thr.items()}

    # index score.py rows by image / probe
    gt_by_img = defaultdict(list)
    for row in S['gt']:
        gt_by_img[row['image']].append(row)
    fd_by_img = defaultdict(list)
    for d in S['fd']:
        fd_by_img[d['image']].append(d)
    pr_by_id = {p['id']: p for p in S['pr']}
    probes_by_img = defaultdict(list)
    for p in probes:
        probes_by_img[p['image']].append(p)

    # oneformer / m2f LUTs as score.py builds them
    v_thing = np.ones(256, bool); v_thing[list(score.V_BACKGROUND)] = False
    v_person = np.zeros(256, bool); v_person[list(score.V_PERSON)] = True
    v_rail = np.zeros(256, bool); v_rail[score.V_RAIL] = True
    of_lab = json.load(open(os.path.join(OUTS, 'oneformer_id2label.json'), encoding='utf-8'))
    o_thing = np.zeros(256, bool); o_person = np.zeros(256, bool); o_rail = np.zeros(256, bool)
    for k, v in of_lab.items():
        k = int(k)
        o_thing[k] = k < 80
        o_person[k] = v == 'person'
        o_rail[k] = v == 'railroad'
    v_thing_np = v_thing & ~v_person
    o_thing_np = o_thing & ~o_person

    img_by_id = {r['id']: r for r in images}
    index = []
    log('building per-sample records ...')
    for r in images:
        iid = r['id']
        g = gt.get(iid)
        rows = gt_by_img.get(iid, [])
        split = rows[0]['split'] if rows else None
        if split is None:
            if g is not None:
                split = g['split']
                if g['split'] == 'test' and g.get('pilot_seen'):
                    split = 'test_pilot_seen'         # score.py primary report
            else:
                split = r['split']
        objs = g['objects'] if g else []
        live = [o for o in objs if not o['truncated']]
        # GT rows with box (score.py appends one row per non-truncated object, in order)
        assert len(live) == len(rows), (iid, len(live), len(rows))
        gtr = []
        for o, row in zip(live, rows):
            hp = {c: int(score.Report.hit(None, row, c, 'person', thr[(c, 'person')])) for c in row['sc']
                  if (c, 'person') in thr and thr[(c, 'person')] is not None}
            ha = {c: int(score.Report.hit(None, row, c, 'any', thr[(c, 'any')])) for c in row['sc']
                  if (c, 'any') in thr and thr[(c, 'any')] is not None}
            gtr.append(dict(k=o['k'], g=o['group'], cls=o['cls'], b=row['bin'], h=o['h_px'], Z=o['Z'], lat=o['lat'],
                            onc=bool(row['onc']), hp=hp, ha=ha))
        # false detections (non-excused, above the fitted threshold of their cue/group) -- what score.py counts
        fds = []
        for d in fd_by_img.get(iid, []):
            t = thr.get((d['cue'], d['grp']))
            if t is None or d['excused'] or d['score'] < t:
                continue
            fds.append(dict(c=d['cue'], g=d['grp'], s=r3(d['score']), band=d['band'], box=[round(x, 1) for x in d['box']]))
        # probes
        prs = []
        for p in probes_by_img.get(iid, []):
            sp = pr_by_id.get(p['id'])
            spl = sp['split'] if sp else p['split']
            ent = dict(id=p['id'], kind=p['kind'], group=p.get('group'), split=spl, box=p['box'], crop=p['crop'],
                       gt_box=p.get('gt_box'), Z=p.get('Z'), h=p.get('obj_px_h'),
                       bin=score.bin_of(p['obj_px_h']) if p.get('obj_px_h') else None, cont=bool(p.get('contaminated')),
                       sc={}, yes={})
            raw_sc = sp['sc'] if sp else {}
            for c, v in raw_sc.items():
                ent['sc'][c] = {k: r3(x) for k, x in v.items()}      # rounded for display only
            # verdict per voter (True = says hazard), from the unrounded scores as score.py compares them
            for c in CUES:
                t = thr.get((c, 'any'))
                if t is not None and c in raw_sc:
                    ent['yes'][c] = raw_sc[c].get('any', 0.0) >= t
            for v in VLMS:
                t = thr.get((v, 'q1'))
                if t is not None and v in raw_sc:
                    ent['yes'][v] = raw_sc[v]['q1'] >= t
            prs.append(ent)

        # ---- outcomes per model
        out = {}
        persons = [x for x in gtr if x['g'] == 'person']
        for c in CUES:
            stage = c.split(':')[0]
            present = (c == 'm2f' and bool(r.get('seg'))) or (c != 'm2f' and iid in outs[stage])
            if not present:
                out[c] = dict(st='missing', trunc=stage in TRUNC_STAGES and metas.get(stage, {}).get('truncated', False))
                continue
            o = dict(st='ok')
            if persons:
                o['n'] = len(persons)
                o['k'] = sum(x['hp'].get(c, 0) for x in persons)
            o['fd'] = sum(1 for d in fds if d['c'] == c)
            cp = [p for p in prs if p['kind'] in ('clear', 'ride_clear') and c in p['yes']]
            o['clr_fire'] = sum(1 for p in cp if p['yes'][c])
            out[c] = o
        for v in VLMS:
            mine = [p for p in prs if v in p['sc']]
            if prs and not mine:
                out[v] = dict(st='missing', trunc=metas.get(v, {}).get('truncated', False))
                continue
            if not prs:
                out[v] = dict(st='none')
                continue
            hz = [p for p in mine if p['kind'] in ('hazard', 'ride_hazard')]
            cl = [p for p in mine if p['kind'] in ('clear', 'ride_clear')]
            st = [p for p in mine if p['kind'] == 'structure']
            out[v] = dict(st='ok', hz=len(hz), hz_yes=sum(p['yes'].get(v, False) for p in hz), cl=len(cl),
                          cl_yes=sum(p['yes'].get(v, False) for p in cl), sp=len(st), sp_yes=sum(p['yes'].get(v, False) for p in st),
                          part=len(mine) < len(prs))
        # ---- flags
        flags = []

        def flag(t, m=None, why=''):
            flags.append(dict(t=t, m=m, why=why))
        if 'm2f' in out and out['m2f']['st'] == 'ok':
            for x in persons:
                if 'm2f' not in x['hp']:
                    continue
                cands_hit = [c for c in CANDIDATES if x['hp'].get(c)]
                cands_have = [c for c in CANDIDATES if c in x['hp']]
                if not x['hp']['m2f'] and cands_hit:
                    for c in cands_hit:
                        flag('base_miss_cand_hit', c, f'person k={x["k"]} ({x["h"]:.0f} px)')
                if x['hp']['m2f'] and cands_have and not cands_hit:
                    flag('base_hit_all_miss', None, f'person k={x["k"]} ({x["h"]:.0f} px)')
        for c in CUES:
            n = out[c].get('fd', 0)
            if n:
                flag('fd_corridor', c, f'{n} non-excused corridor detection(s) above threshold')
            if out[c].get('clr_fire'):
                flag('clear_probe_fire', c, f'fires on {out[c]["clr_fire"]} clear-track probe(s)')
        for v in VLMS:
            o = out[v]
            if o.get('cl_yes'):
                flag('vlm_yes_clear', v, f'yes on {o["cl_yes"]}/{o["cl"]} clear probe(s)')
            if o.get('hz') and o['hz_yes'] < o['hz']:
                flag('vlm_no_hazard', v, f'no on {o["hz"] - o["hz_yes"]}/{o["hz"]} hazard probe(s)')
        for p in prs:
            ys = [p['yes'][c] for c in VOTERS if c in p['yes']]
            if sum(ys) >= 2 and len(ys) - sum(ys) >= 2:
                flag('disagree', None, f'{p["id"]}: {sum(ys)} hazard vs {len(ys) - sum(ys)} clear')
        haz_objs = [o for o in objs if o['group'] in HAZ_GROUPS]
        for o in haz_objs:
            if o['h_px'] is not None and o['h_px'] < 14:
                flag('gt_small', None, f'{o["group"]} k={o["k"]} {o["h_px"]:.1f} px')
            if touches_border(o['box']):
                flag('gt_border', None, f'{o["group"]} k={o["k"]} touches the border' + (' (truncated)' if o['truncated'] else ''))
        if out['owlv2:dets']['st'] == 'missing':
            flag('trunc_missing', 'owlv2:dets', 'OWLv2 stage cut at 1292/1798 images')
        if out['vlm_smol']['st'] == 'missing' or out['vlm_smol'].get('part'):
            flag('trunc_missing', 'vlm_smol', 'SmolVLM stage cut at 328/880 probes')
        if r.get('pilot_seen') or r.get('pilot_scene'):
            flag('pilot', None, 'pilot-seen image' if r.get('pilot_seen') else 'scenario touched by the pilot')
        if split == 'fit':
            flag('fit', None, 'threshold-fitting split')
        if r['dataset'] == 'ride':
            flag('ride', None, 'ride frame: in-sample, hindsight labels')
        for msg in label_problems(objs):
            flag('label_problem', None, msg)

        hs = [x['h'] for x in persons if x['h'] is not None]
        bins = sorted({x['b'] for x in gtr if x['b']}, key=score.BIN_NAMES.index)
        rec = dict(id=iid, ds=r['dataset'], sc=r['scenario'], split=split, ps=bool(r.get('pilot_seen')),
                   pscn=bool(r.get('pilot_scene')), corr=bool(g and g['corridor']), np=len(persons),
                   no=sum(1 for x in gtr if x['g'] in ('object', 'vehicle', 'animal', 'train')),
                   ntr=sum(1 for o in objs if o['truncated']), nstr=sum(1 for x in gtr if x['g'] == 'structure'),
                   hmin=min(hs) if hs else None, hmax=max(hs) if hs else None, bins=bins, out=out, flags=flags,
                   gtr=[dict(g=x['g'], b=x['b'], onc=x['onc'], hp=x['hp'], ha=x['ha']) for x in gtr],
                   fd=[[d['c'], d['g'], d['band']] for d in fds], npr=len(prs),
                   prs=[dict(kind=p['kind'], group=p['group'], split=p['split'], bin=p['bin'], yes=p['yes'])
                        for p in prs])
        index.append(rec)

        # ---- per-sample raw file
        raw = dict(id=iid, meta=dict(dataset=r['dataset'], scenario=r['scenario'], split=split, manifest_split=r['split'],
                                     pilot_seen=r.get('pilot_seen'), pilot_scene=r.get('pilot_scene'), f_px=r.get('f_px'),
                                     src=r.get('src'), seg=r.get('seg'), file=r['file']),
                   objects=objs, structures=(g or {}).get('structures', []), excuse=(g or {}).get('excuse', []),
                   hazard_Z=(g or {}).get('hazard_Z', []), ride_Z=(g or {}).get('ride_Z'),
                   corridor=[[c[0], c[1], c[2], c[3]] for c in (g['corridor'] if g else [])][::4],
                   gt_scores=[dict(k=o['k'], sc={c: {k: r3(v) for k, v in s.items()} for c, s in row['sc'].items()})
                              for o, row in zip(live, rows)],
                   fd=fds, probes=prs, dets={}, seg={}, depth=None, vlm={})
        for st_, keys in (('rtdetr', ('dets', 'dets_hi')), ('rtdetr18', ('dets', 'dets_hi')), ('owlv2', ('dets',)), ('gdino', ('dets',))):
            if iid in outs[st_]:
                for k in keys:
                    raw['dets'][f'{st_}:{k}'] = outs[st_][iid].get(k, [])
                raw.setdefault('sec', {})[st_] = outs[st_][iid].get('sec')
        if iid in outs['depth']:
            raw['depth'] = {k: outs['depth'][iid][k] for k in ('min', 'max', 'sec')}
        for v in VLMS:
            for p in prs:
                if p['id'] in outs[v]:
                    raw['vlm'].setdefault(v, {})[p['id']] = {q: outs[v][p['id']][q] for q in ('q1', 'q2')}
        rec['_raw'] = raw

    # ---- images, overlays, depth (one pass over the tar, reading members on demand)
    n_pic = 0
    if True:   # existing pictures are kept and not rewritten
        log(f'free space {check_space():.2f} GB; writing images ...')
        want = {img_by_id[x['id']]['file']: x for x in index}
        with tarfile.open(TAR) as tf:
            for m in tf:
                if m.name not in want:
                    continue
                rec = want[m.name]
                iid = rec['id']
                if a.limit and n_pic >= a.limit:
                    break
                if n_pic % 200 == 0:
                    check_space()
                    log('images', n_pic)
                p_img = os.path.join(DST, 'img', iid + '.jpg')
                p_th = os.path.join(DST, 'thumb', iid + '.jpg')
                if not (os.path.exists(p_img) and os.path.exists(p_th)):
                    buf = np.frombuffer(tf.extractfile(m).read(), np.uint8)
                    im = cv2.imdecode(buf, cv2.IMREAD_COLOR)
                    if im.shape[1] > 1280:
                        im = cv2.resize(im, (1280, round(im.shape[0] * 1280 / im.shape[1])), interpolation=cv2.INTER_AREA)
                    cv2.imwrite(p_img, im, [cv2.IMWRITE_JPEG_QUALITY, 80])
                    th = cv2.resize(im, (256, round(im.shape[0] * 256 / im.shape[1])), interpolation=cv2.INTER_AREA)
                    cv2.imwrite(p_th, th, [cv2.IMWRITE_JPEG_QUALITY, 75])
                raw = rec['_raw']
                # baseline (Mask2Former Vistas) outlines
                seg = img_by_id[iid].get('seg')
                if seg and os.path.exists(os.path.join(ROOT, seg)):
                    lab = np.array(Image.open(os.path.join(ROOT, seg)))
                    po = os.path.join(DST, 'ovl', iid + '_m2f.png')
                    if not os.path.exists(po):
                        outline_png(lab, [(3, v_rail), (2, v_thing_np), (1, v_person)], po)
                    raw['seg']['m2f'] = dict(png='ovl/' + iid + '_m2f.png', **blob_summary(lab, v_person, v_thing, v_rail))
                if iid in outs['oneformer']:
                    pp = os.path.join(OUTS, outs['oneformer'][iid]['png'])
                    if os.path.exists(pp):
                        lab = np.array(Image.open(pp))
                        po = os.path.join(DST, 'ovl', iid + '_oneformer.png')
                        if not os.path.exists(po):
                            outline_png(lab, [(3, o_rail), (2, o_thing_np), (1, o_person)], po)
                        raw['seg']['oneformer'] = dict(png='ovl/' + iid + '_oneformer.png',
                                                       **blob_summary(lab, o_person, o_thing, o_rail))
                if iid in outs['depth']:
                    dr = outs['depth'][iid]
                    pp = os.path.join(OUTS, dr['png'])
                    po = os.path.join(DST, 'depth', iid + '.jpg')
                    if os.path.exists(pp):
                        if not os.path.exists(po):
                            q16 = np.array(Image.open(pp)).astype(np.float32) / 65535.0
                            q8 = cv2.resize((q16 * 255).astype(np.uint8), (640, 360), interpolation=cv2.INTER_AREA)
                            cv2.imwrite(po, cv2.applyColorMap(q8, cv2.COLORMAP_TURBO), [cv2.IMWRITE_JPEG_QUALITY, 75])
                        raw['depth']['jpg'] = 'depth/' + iid + '.jpg'
                        # plane fit as score.py does it (needs the baseline rail labels and the corridor)
                        g = gt.get(iid)
                        if g and seg and os.path.exists(os.path.join(ROOT, seg)):
                            corr = score.Corr(g['corridor'])
                            base = np.array(Image.open(os.path.join(ROOT, seg)))
                            dq = score.depth_q(dr, OUTS, base, corr)
                            raw['depth']['plane'] = None if dq is None else dict(a=float(dq[1]), b=float(dq[2]))
                n_pic += 1
    # ---- write
    log('writing json ...')
    for rec in index:
        raw = rec.pop('_raw')
        wjson(os.path.join(DST, 'samples', rec['id'] + '.json'), raw)
    ref = parse_score_md(os.path.join(VC, 'results', 'score.md'))
    rerun_md = os.path.join(DST, 'score_rerun', 'score.md')
    rerun_same = None
    if os.path.exists(rerun_md):
        rerun_same = open(rerun_md, encoding='utf-8').read() == open(os.path.join(VC, 'results', 'score.md'), encoding='utf-8').read()
    # latency recomputed directly from the *_lat.jsonl files (score.py rule: drop the first 5 frames)
    lat = {}
    for name in ('rtdetr', 'rtdetr18', 'owlv2', 'gdino', 'oneformer', 'depth'):
        p = os.path.join(OUTS, name + '_lat.jsonl')
        if os.path.exists(p):
            rows = [json.loads(x) for x in open(p, encoding='utf-8') if x.strip()][5:]
            q = lambda k, pc: 1000 * float(np.percentile([x[k] for x in rows], pc))
            lat[name] = dict(alone_med=q('model', 50), alone_p95=q('model', 95), m2f_full_p95=q('m2f_full', 95),
                             m2f_crop_p95=q('m2f_crop', 95), pair_p95=q('pair', 95), n=len(rows))
    for v in VLMS:
        xs = [o['q1']['sec'] for o in outs[v].values()][5:]
        if xs:
            lat[v] = dict(alone_med=1000 * float(np.median(xs)), alone_p95=1000 * float(np.percentile(xs, 95)), n=len(xs))
    data = dict(
        built=time.strftime('%Y-%m-%d %H:%M:%S'), cues=CUES, vlms=VLMS, short=SHORT, candidates=CANDIDATES, voters=VOTERS,
        bins=score.BIN_NAMES, bands=score.BAND_NAMES, thr=thr_s, frames={f'{k[0]}|{k[1]}': v for k, v in S['frames'].items()},
        metas={k: dict(truncated=v.get('truncated'), n_new=v.get('n_new'), dtype=v.get('dtype'), model=v.get('model'))
               for k, v in metas.items()},
        lat=lat, ref=ref, ref_thr_json=json.load(open(os.path.join(VC, 'results', 'score.json'), encoding='utf-8'))['thresholds'],
        rerun_identical=rerun_same, pass_marks=S.get('pass_marks'), samples=index)
    wjson(os.path.join(DST, 'data.json'), data)
    sz = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(DST) for f in fs) / 1e6
    log(f'done: {len(index)} samples, {n_pic} pictures this run, runs/vision_dash = {sz:.0f} MB, '
        f'free {free_gb(ROOT):.2f} GB, rerun score.md identical to committed: {rerun_same}')
    log('flags:', dict(Counter(f['t'] for x in index for f in x['flags'])))


if __name__ == '__main__':
    main()
