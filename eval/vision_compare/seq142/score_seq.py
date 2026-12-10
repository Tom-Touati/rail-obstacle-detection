"""Issue #142: score the sequence run with a k-of-n persistence filter (protocol: eval/out/tests/142_prereg.md).

    python score_seq.py --pkg <pkg> --seg <baseline seg dir> --outputs <run_models out dir> --report <dir>
                        [--k 3 --n 5] [--include-prev] [--exclude-pilot-scenes]

The filter is applied to the baseline (Mask2Former labels) and to every frame model in the same way; the filtered
per-frame evidence then goes through the frozen scorer eval/vision_compare/score.py (imported, not modified): same
metrics, threshold rules on the fit split, and pass-mark table. Latency (P4/V4) is reported, not a gate. Python 3.8+,
numpy, opencv, pillow. Writes UTF-8.
"""
import argparse, json, math, os, sys
from collections import OrderedDict, defaultdict

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import score as S  # noqa: E402  frozen scorer (eval/vision_compare/score.py)

# ---------------- pre-registered constants (142_prereg.md sections 4-6)
TOL_PX_PER_FRAME = 4.0        # extra foot-point tolerance per frame of gap
SIZE_RATIO = 2.0              # supporting box height within [1/2, 2] x
CLEAR_GRID = [round(0.01 * k, 2) for k in range(1, 101)]    # depth tau_E and VLM thresholds (fit clear probes)
V_BG, V_THING_NP = 29, 59     # Vistas 'Terrain' (background), 'Other Vehicle' (non-person thing)
O_BG, O_THING_NP = 126, 1     # COCO panoptic 'dirt-merged' (stuff, not railroad), 'bicycle' (non-person thing)
RAW_FLOOR = 0.05              # raw score floor of run_models.py (RAW_THR)
DET_KEYS = {'rtdetr': ('dets', 'dets_hi'), 'rtdetr18': ('dets', 'dets_hi'), 'owlv2': ('dets',), 'gdino': ('dets',)}


def jload(p):
    return json.load(open(p, encoding='utf-8'))


def foot(b):
    return (b[0] + b[2]) / 2.0, b[3], b[2] - b[0], b[3] - b[1]


def consistent(b, b2, j):
    """b (scored frame) and b2 (j frames earlier) are at a consistent image/ground position."""
    u, v, w, h = foot(b)
    u2, v2, w2, h2 = foot(b2)
    if h <= 0 or h2 <= 0 or not (1.0 / SIZE_RATIO <= h2 / h <= SIZE_RATIO):
        return False
    return abs(u - u2) <= 0.25 * (w + w2) + TOL_PX_PER_FRAME * j and abs(v - v2) <= 0.25 * (h + h2) + TOL_PX_PER_FRAME * j


def kth_support(vals, need):
    """need-th largest of the per-frame support values (need = k-1); 1.0 when nothing is needed."""
    if need <= 0:
        return 1.0
    vals = sorted(vals, reverse=True)
    return vals[need - 1] if len(vals) >= need else 0.0


def fam(label):
    return 'person' if label in S.PERSON_LABELS else 'obj'


def filter_dets(cur, prev, need):
    """cur: [[label, score, box]] of the scored frame; prev: list over j=1..n-1 of the same lists (j frames earlier).
    Filtered score = min(score, need-th largest over j of the best consistent same-family score). Kept if >= raw floor."""
    out = []
    for l, s, b in cur:
        sup = []
        for j, pl in enumerate(prev, start=1):
            sup.append(max([s2 for l2, s2, b2 in pl if fam(l2) == fam(l) and consistent(b, b2, j)] or [0.0]))
        sf = min(s, kth_support(sup, need))
        if sf >= RAW_FLOOR:
            out.append([l, round(sf, 4), b])
    return out


class BlobCache:
    def __init__(self, n=64):
        self.d, self.n = OrderedDict(), n

    def get(self, key, fn):
        if key in self.d:
            self.d.move_to_end(key)
            return self.d[key]
        v = fn()
        self.d[key] = v
        if len(self.d) > self.n:
            self.d.popitem(last=False)
        return v


def blob_boxes(mask):
    n, cc, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    return cc, [(k, [float(st[k, 0]), float(st[k, 1]), float(st[k, 0] + st[k, 2]), float(st[k, 1] + st[k, 3])]) for k in range(1, n)]


def filter_lab(labs, plut, tlut, bg, np_thing, need):
    """labs: label maps oldest..scored. Blobs (8-connected) of the person mask and of the thing mask in the scored frame
    are kept if at least `need` earlier frames have a consistent blob of the same mask; dropped person pixels inside a
    kept thing blob become a non-person thing, other dropped pixels become background."""
    cur = labs[-1]
    if need <= 0:
        return cur
    res = {}
    for name, lut in (('p', plut), ('t', tlut)):
        cc, bl = blob_boxes(lut[cur])
        prevb = [blob_boxes(lut[labs[-1 - j]])[1] for j in range(1, len(labs))]
        keep = np.zeros(len(bl) + 1, bool)
        for k, b in bl:
            cnt = sum(any(consistent(b, b2, j) for _, b2 in prevb[j - 1]) for j in range(1, len(labs)))
            keep[k] = cnt >= need
        res[name] = keep[cc] & lut[cur]
    pm, tm = plut[cur], tlut[cur]
    out = cur.copy()
    out[pm & ~res['p'] & res['t']] = np_thing
    out[tm & ~res['t'] & ~(pm & res['p'])] = bg
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pkg', required=True)
    ap.add_argument('--seg', required=True, help='baseline Mask2Former output dir (labels/<id>.png)')
    ap.add_argument('--outputs', required=True)
    ap.add_argument('--report', required=True)
    ap.add_argument('--k', type=int, default=3)
    ap.add_argument('--n', type=int, default=5)
    ap.add_argument('--include-prev', action='store_true', help='keep test frames scored by the pilot or the first comparison')
    ap.add_argument('--exclude-pilot-scenes', action='store_true', help='also drop test frames of pilot-touched scenarios')
    a = ap.parse_args()
    a.dry_run, a.include_pilot = False, a.include_prev
    os.makedirs(a.report, exist_ok=True)
    need = a.k - 1
    man = os.path.join(a.pkg, 'manifest')
    gt, probes, corr_all = jload(os.path.join(man, 'gt.json')), jload(os.path.join(man, 'probes.json')), jload(os.path.join(man, 'corr.json'))
    outs = {name: S.jl(os.path.join(a.outputs, name + '.jsonl'))
            for name in ('rtdetr', 'rtdetr18', 'owlv2', 'gdino', 'oneformer', 'depth') + tuple(S.VLMS)}
    excluded = 0
    for iid, g in gt.items():
        g['window'] = g['window'][-a.n:]
        if g['split'] == 'test' and not a.include_prev and (g['prev_scored'] or g['pilot_seen_orig'] or
                                                            (a.exclude_pilot_scenes and g['pilot_scene'])):
            g['split'] = 'test_pilot_seen'
            excluded += 1
    for p in probes:
        p['split_orig'] = p['split']
        if gt[p['image']]['split'] == 'test_pilot_seen':
            p['split'] = 'test_pilot_seen'
    v_thing = np.ones(256, bool); v_thing[list(S.V_BACKGROUND)] = False
    v_person = np.zeros(256, bool); v_person[list(S.V_PERSON)] = True
    v_rail = np.zeros(256, bool); v_rail[S.V_RAIL] = True
    of_lab = jload(os.path.join(a.outputs, 'oneformer_id2label.json')) if os.path.exists(os.path.join(a.outputs, 'oneformer_id2label.json')) else {}
    o_thing = np.zeros(256, bool); o_person = np.zeros(256, bool); o_rail = np.zeros(256, bool)
    for k, v in of_lab.items():
        k = int(k)
        o_thing[k] = k < 80
        o_person[k] = v == 'person'
        o_rail[k] = v == 'railroad'
    assert not o_thing[O_BG] and not o_rail[O_BG] and o_thing[O_THING_NP] or not of_lab
    assert not v_thing[V_BG] and v_thing[V_THING_NP] and not v_person[V_THING_NP]

    lab_cache, of_cache, dq_cache = BlobCache(), BlobCache(), BlobCache(12)
    base_path = lambda i: os.path.join(a.seg, 'labels', i + '.png')
    load_png = lambda p: np.array(Image.open(p)) if os.path.exists(p) else None

    def raw_lab(i):
        return lab_cache.get(i, lambda: load_png(base_path(i)))

    def of_img(i):
        r = outs['oneformer'].get(i)
        return of_cache.get(i, lambda: load_png(os.path.join(a.outputs, r['png'])) if r else None)

    def dq_of(i):
        if i not in outs['depth']:
            return None
        return dq_cache.get(i, lambda: S.depth_q(outs['depth'][i], a.outputs, raw_lab(i), S.Corr(corr_all[i])))

    cues = []
    for m, v in S.DETECTORS:
        if outs[m]:
            cues.append(f'{m}:{v}')
    cues.append('m2f')
    if outs['oneformer']:
        cues.append('oneformer')
    gt_rows, fd_rows, probe_rows = [], [], []
    frames = defaultdict(int)
    probes_by_img = defaultdict(list)
    for p in probes:
        probes_by_img[p['image']].append(p)
    complete = defaultdict(lambda: [0, 0])
    for n_img, (iid, g) in enumerate(sorted(gt.items())):
        if n_img % 200 == 0:
            print('scored frames', n_img, flush=True)
        win = g['window']
        corr = S.Corr(g['corridor'])
        if corr.ok:
            frames[(g['dataset'], g['split'])] += 1
        labs = [raw_lab(w) for w in win]
        base_lab = filter_lab(labs, v_person, v_thing, V_BG, V_THING_NP, need) if all(x is not None for x in labs) else None
        of_lab_img = None
        if outs['oneformer'] and all(w in outs['oneformer'] for w in win):
            ol = [of_img(w) for w in win]
            if all(x is not None for x in ol):
                of_lab_img = filter_lab(ol, o_person, o_thing, O_BG, O_THING_NP, need)
        dets = {}
        for m, keys in DET_KEYS.items():
            ok = all(w in outs[m] for w in win)
            complete[m][0] += ok
            complete[m][1] += 1
            if not ok:
                continue
            for v in keys:
                cur = [d for d in outs[m][iid].get(v, []) if d[2][3] - d[2][1] >= S.MIN_DET_H]
                prev = [outs[m][win[-1 - j]].get(v, []) for j in range(1, len(win))]
                dets[f'{m}:{v}'] = [(S.det_groups(l), s, b) for l, s, b in filter_dets(cur, prev, need)]
        if base_lab is not None:
            dets['m2f'] = S.seg_blobs(base_lab, S.V_PERSON, v_thing)
        if of_lab_img is not None:
            dets['oneformer'] = S.seg_blobs(of_lab_img, [k for k in range(256) if o_person[k]], o_thing)
        for m in ('oneformer', 'depth'):
            complete[m][0] += all(w in outs[m] for w in win)
            complete[m][1] += 1
        dqs = None
        if all(w in outs['depth'] for w in win):
            dqs = [dq_of(w) for w in win]
            if dqs[-1] is None:
                dqs = None

        def depth_sf(box):
            if dqs is None:
                return None
            s0 = S.depth_stand_frac(dqs[-1], box)
            if s0 is None:
                return None
            sup = []
            for j in range(1, len(win)):
                x = S.depth_stand_frac(dqs[-1 - j], box) if dqs[-1 - j] is not None else None
                sup.append(0.0 if x is None else x)
            return min(s0, kth_support(sup, need))

        for o in g['objects']:
            if o['truncated']:
                continue
            row = dict(image=g['cluster'], dataset=g['dataset'], split=g['split'], scenario=g['scenario'], group=o['group'],
                       bin=S.bin_of(o['h_px']), Z=o['Z'], onc=o['lat'] is not None and abs(o['lat']) <= 2.5, sc={})
            for c, dl in dets.items():
                if c in S.SEGMENTERS:
                    lab = base_lab if c == 'm2f' else of_lab_img
                    plut, tlut, rlut = (v_person, v_thing, v_rail) if c == 'm2f' else (o_person, o_thing, o_rail)
                    hp, _ = S.seg_hit(lab, o['box'], plut)
                    ht, _ = S.seg_hit(lab, o['box'], tlut)
                    _, leak = S.seg_hit(lab, o['box'], rlut)
                    row['sc'][c] = {'person': 1.0 if hp else 0.0, 'any': 1.0 if ht else 0.0, 'objq': 1.0 if ht else 0.0, 'leak': leak}
                else:
                    best = {'person': 0.0, 'objq': 0.0, 'any': 0.0, 'vehicle': 0.0, 'animal': 0.0}
                    for gs, s, b in dl:
                        if s > max(best[k] for k in gs if k in best) and S.box_match(b, o['box']):
                            for k in gs:
                                if k in best:
                                    best[k] = max(best[k], s)
                    row['sc'][c] = best
            if o['Z'] is not None and o['Z'] <= S.DEPTH_MAX_Z:
                sf = depth_sf(o['box'])
                if sf is not None:
                    row['sc']['depth'] = {'any': sf, 'leak': 1.0 - sf}
            gt_rows.append(row)
        hz = [o['Z'] for o in g['objects'] if o['Z'] is not None and o['group'] in ('person', 'vehicle', 'animal', 'object', 'train')]
        hz += g.get('hazard_Z', [])
        if corr.ok:
            for c, dl in dets.items():
                for grp in S.GROUPS:
                    dd = S.nms([d for d in dl if grp in d[0] or (grp == 'objq' and c in S.SEGMENTERS)])
                    for gs, s, b in dd:
                        z = corr.foot_in(b)
                        if z is None:
                            continue
                        exc = any(S.excuse_match(b, e) for e in g['excuse']) or any(abs(z - zz) <= S.FD_EXCL_M for zz in hz)
                        fd_rows.append(dict(cue=c, grp=grp, split=g['split'], dataset=g['dataset'], scenario=g['scenario'],
                                            image=iid, score=s, band=S.band_of(z), excused=exc, box=b))
        for p in probes_by_img.get(iid, []):
            pr = dict(id=p['id'], kind=p['kind'], dataset=p['dataset'], split=p['split'], split_orig=p['split_orig'],
                      group=p.get('group'), bin=S.bin_of(p['obj_px_h']) if p.get('obj_px_h') else None,
                      contaminated=bool(p.get('contaminated')), sc={})
            x0, y0, x1, y1 = p['box']
            hgt = y1 - y0
            for c, dl in dets.items():
                best = {'person': 0.0, 'objq': 0.0, 'any': 0.0}
                for gs, s, b in dl:
                    cx = (b[0] + b[2]) / 2
                    if x0 <= cx <= x1 and y1 - S.PROBE_ROW_LO * hgt <= b[3] <= y1 + S.PROBE_ROW_HI * hgt:
                        for k in S.GROUPS:
                            if k in gs:
                                best[k] = max(best[k], s)
                pr['sc'][c] = best
            if p['Z'] <= S.DEPTH_MAX_Z:
                sf = depth_sf(p.get('gt_box') or p['box'])
                if sf is not None:
                    pr['sc']['depth'] = {'any': sf}
            for vm in S.VLMS:               # VLMs: single-frame verifier on the scored frame (prereg section 5)
                if p['id'] in outs[vm]:
                    o = outs[vm][p['id']]
                    pr['sc'][vm] = {'q1': o['q1']['p_yes'], 'q2': o['q2']['p_yes']}
            probe_rows.append(pr)

    class Report(S.Report):
        @staticmethod
        def clear_thr(ys):                 # prereg section 6: finer grid (0.01 steps up to 1.00) for depth and VLMs
            if not ys:
                return None
            for t in CLEAR_GRID:
                if np.mean(np.array(ys) >= t) <= S.CLEAR_MAX:
                    return t
            return None

    rep = Report(a, cues, gt_rows, fd_rows, frames, probe_rows, outs)
    rep.L.append(f'#142 sequence scoring: persistence filter k={a.k} of n={a.n} (needs {need} supporting earlier frames); '
                 f'test frames excluded as previously scored: {excluded}; '
                 + ('INCLUDING previously scored test frames' if a.include_prev else 'previously scored test frames EXCLUDED')
                 + ('; pilot-touched scenarios excluded' if a.exclude_pilot_scenes else ''))
    rep.run()
    extra(rep, a, complete, excluded)


def extra(rep, a, complete, excluded):
    """#142 verdicts: frame models (P1 or P2) and P3; VLMs per question V1 and V2 and V3. Latency reported only."""
    P, L = rep.J['pass_marks'], []
    J = dict(k=a.k, n=a.n, include_prev=a.include_prev, exclude_pilot_scenes=a.exclude_pilot_scenes, excluded_test_frames=excluded,
             window_complete={m: f'{c[0]}/{c[1]}' for m, c in complete.items()}, frame=OrderedDict(), vlm=OrderedDict(), latency={})
    L += ['', '## 11. #142 verdicts (persistence-filtered; latency is not a gate)', '',
          '| candidate | P1 | P2 | P3 | verdict (P1 or P2) and P3 | not met |', '|---|---|---|---|---|---|']
    for c, r in P.items():
        if c.startswith('vlm'):
            continue
        ok = (r['P1']['ok'] or r['P2']['ok']) and r['P3']['ok']
        miss = [k for k in ('P1', 'P2', 'P3') if not r[k]['ok']]
        v = ('PASS' if r['P1']['ok'] else 'PROVISIONAL (P2 only)') if ok else 'FAIL'
        J['frame'][c] = dict(verdict=v, P1=r['P1'], P2=r['P2'], P3=r['P3'], not_met=miss)
        L.append(f'| {c} | {r["P1"]["detail"]} | {r["P2"]["detail"]} | {r["P3"]["detail"]} | **{v}** | {", ".join(miss) or "-"} |')
    L += ['', '| VLM | question | thr | V1 clear false-yes <= 0.05, upper <= 0.10 | V2 structures no >= 0.90 (this report) | '
          'V2 (all test structures, incl. previously scored) | V3 hazard yes >= 0.60 | verdict (V1, V2 here or all, V3) |',
          '|---|---|---|---|---|---|---|---|']
    for v in rep.vlms:
        for q in ('q1', 'q2'):
            t = rep.thr.get((v, q))
            if t is None:
                L.append(f'| {v} | {q} | none | | | | | FAIL |')
                J['vlm'][f'{v}|{q}'] = dict(verdict='FAIL', reason='no threshold')
                continue
            te = [p for p in rep.pr if p['split'] == 'test' and v in p['sc']]
            st_all = [p for p in rep.pr if p['split_orig'] == 'test' and p['kind'] == 'structure' and v in p['sc']]
            cl, st, hz = ([p for p in te if p['kind'] == k] for k in ('clear', 'structure', 'hazard'))
            kc, ks, kh, ka = (sum(p['sc'][v][q] >= t for p in x) for x in (cl, st, hz, st_all))
            v1 = bool(cl) and kc / len(cl) <= 0.05 and S.wilson(kc, len(cl))[1] <= 0.10
            v2 = bool(st) and (len(st) - ks) / len(st) >= 0.90
            v2a = bool(st_all) and (len(st_all) - ka) / len(st_all) >= 0.90
            v3 = bool(hz) and kh / len(hz) >= 0.60
            ok = v1 and (v2 if st else v2a) and v3
            J['vlm'][f'{v}|{q}'] = dict(thr=t, V1=v1, V2=v2 if st else None, V2_all=v2a, V3=v3, verdict='PASS' if ok else 'FAIL',
                                        V1_detail=S.fmt(kc, len(cl)), V2_detail=S.fmt(len(st) - ks, len(st)),
                                        V2_all_detail=S.fmt(len(st_all) - ka, len(st_all)), V3_detail=S.fmt(kh, len(hz)))
            L.append(f'| {v} | {q} | {t} | {S.fmt(kc, len(cl))} | {S.fmt(len(st) - ks, len(st))} | {S.fmt(len(st_all) - ka, len(st_all))} | '
                     f'{S.fmt(kh, len(hz))} | **{"PASS" if ok else "FAIL"}** |')
    L += ['', '### Latency (reported, not a gate) and how each model would run at 5 fps on this T4', '',
          '| model | alone median ms | alone p95 ms | run mode at a 200 ms frame period |', '|---|---|---|---|']
    for name, d in rep.lat.items():
        if 'alone_p95' in d:
            k = max(1, math.ceil(d['alone_p95'] / 200.0))
            mode = 'every frame' if k == 1 else f'every k-th frame, k = {k} (ceil(p95 / 200 ms))'
            J['latency'][name] = dict(d, mode=mode, k=k)
            L.append(f'| {name} | {d["alone_med"]:.0f} | {d["alone_p95"]:.0f} | {mode} |')
        else:
            J['latency'][name] = dict(d, mode='asynchronous verifier, delay = median per probe and question')
            L.append(f'| {name} (per probe and question) | {d["q1_med"]:.0f} | {d["q1_p95"]:.0f} | asynchronous verifier |')
    L += ['', f'Window completeness (scored frames whose whole window has outputs): '
          + ', '.join(f'{m} {c[0]}/{c[1]}' for m, c in complete.items())]
    with open(os.path.join(a.report, 'score.md'), 'a', encoding='utf-8') as fh:
        fh.write('\n'.join(L) + '\n')
    with open(os.path.join(a.report, 'seq142.json'), 'w', encoding='utf-8') as fh:
        json.dump(J, fh, indent=1, default=str)
    print('\n'.join(L))


if __name__ == '__main__':
    main()
