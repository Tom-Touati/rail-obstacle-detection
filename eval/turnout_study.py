"""Turnout study (pre-registration: eval/out/turnout_prereg.md, frozen). Held-out turnout detection on the by-eye labelled sets
HR (RailGoerl24), HO (OSDaR23), HV (ride, in-sample) and the mask-level synthetic turnouts HS.

    python eval/turnout_study.py detect [--sol solution_v23] [--out eval/out/turnout_detect.json]
    python eval/turnout_study.py synth  [--sol solution_v23] [--out eval/out/turnout_synth.json]
    python eval/turnout_study.py report                     # tables -> eval/out/turnout_detect.md

Never reads evaluate.py. Labels (eval/labels/turnout_*.json) were written by eye before any detector output.
"""
import argparse, csv, json, math, os, sys
import numpy as np
from PIL import Image

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
MAIN = os.environ.get('RAIL_MAIN', os.path.dirname(PKG) + '/home_assignment_25x1')
OSD = os.environ.get('OSDAR_DIR', PKG + '/eval/external/osdar23_server')
ZMAX = 250.0                                         # a turnout zone counts if its near edge is within this range (prereg TD1)


def setup(sol):
    sys.path.insert(0, os.path.join(PKG, sol))
    global P, C
    import params as P_
    import camera as C_
    P, C = P_, C_
    return P, C


BASE = None


def set_geom(**kw):
    global BASE
    if BASE is None:
        BASE = {k: getattr(P, k) for k in ('F_PX', 'F_TIMES_H', 'F_FOOT', 'CAM_H', 'V_H', 'U_VP')}
    for k, v in BASE.items():
        setattr(P, k, kw.get(k, v))


def read_png(path):
    return np.array(Image.open(path))


def v16_wide(view):
    """v16's corridor-based width cue as a turnout flag: >= TURNOUT_MIN_ROWS rows within ZMAX with corridor / expected width >= 1.4."""
    d = np.arange(view.H) - view.v_h
    with np.errstate(invalid='ignore', divide='ignore'):
        wexp = P.RAIL_BAND_W * np.maximum(d, 0) / P.CAM_H
        ok = np.isfinite(view.corridor_px) & (d >= 8) & (wexp > 1) & (view.corridor_px / wexp >= 1.4) & (P.F_TIMES_H / np.maximum(d, 1) <= ZMAX)
    return int(ok.sum()) >= P.TURNOUT_MIN_ROWS


def wide_share(view):
    """Share of followed rows within ZMAX whose corridor / expected width >= 1.4 (the v16 'wide' cell), for either follower."""
    d = np.arange(view.H) - view.v_h
    with np.errstate(invalid='ignore', divide='ignore'):
        wexp = P.RAIL_BAND_W * np.maximum(d, 0) / P.CAM_H
        rows = np.isfinite(view.corridor_px) & (d >= 8) & (wexp > 1) & (P.F_TIMES_H / np.maximum(d, 1) <= ZMAX)
        wide = rows & (view.corridor_px / wexp >= 1.4)
    return float(wide.sum() / max(1, rows.sum()))


def frame_result(lab, rail, track, v_h=None):
    """v23 flag and the v16 comparator on one frame (same segmentation)."""
    P.OT_ENABLE = False
    v0 = C.FrameView(lab, rail, v_h)
    wide16 = v16_wide(v0)
    ws16 = wide_share(v0)
    P.OT_ENABLE = True
    v1 = C.FrameView(lab, rail, v_h, track)
    zones = [z for z in v1.turnout_zones if z[0] <= ZMAX]
    return dict(ws16=round(ws16, 3), ws23=round(wide_share(v1), 3), flag=bool(zones), zones=[(round(a, 1), round(b, 1)) for a, b in zones], wide16=wide16, own_ok=bool(v1.own_ok),
                reach=round(v1.reach_m, 1), exc_max=round(float(np.nanmax(v1.excess_px / np.maximum(1.0, P.RAIL_BAND_W * np.maximum(np.arange(v1.H) - v1.v_h, 0) / P.CAM_H))), 2)), v1


def ring_labels(v, lab):
    """Label histogram (class id -> pixels) in a 6 px ring around the contiguous-excess pixels of the turnout rows."""
    import cv2
    rows = np.nonzero(v.turnout_row)[0]
    if len(rows) == 0:
        return {}
    d = np.arange(v.H) - v.v_h
    m = np.zeros(v.rail.shape, np.uint8)
    for r in rows:
        w = P.RAIL_BAND_W * d[r] / P.CAM_H
        half = 0.5 * (1 + P.OT_MARGIN) * w + P.OT_EDGE_PX
        lo, hi = int(max(0, v._uhat[r] - P.OT_RING_W * w)), int(min(m.shape[1], v._uhat[r] + P.OT_RING_W * w))
        a, b = int(max(0, v._uhat[r] - half)), int(min(m.shape[1], v._uhat[r] + half))
        seg = v.rail[r, lo:hi].astype(np.uint8)
        seg2 = seg.copy(); seg2[max(0, a - lo):max(0, b - lo)] = 0
        m[r, lo:hi] = seg2
    dil = cv2.dilate(m, np.ones((13, 13), np.uint8))
    ring = (dil > 0) & (m == 0)
    ids, cnt = np.unique(lab[ring], return_counts=True)
    return {int(i): int(c) for i, c in zip(ids, cnt)}


def detect(a):
    setup(a.sol)
    out = {}
    # HR: RailGoerl24, per-scenario geometry, single frames (no memory)
    geo = json.load(open(os.path.join(PKG, 'eval', 'out', 'cue_refit_geometry.json')))
    f = geo['f_px']
    RG = MAIN + '/eval/external/railgoerl24/seg/'
    res = []
    for e in json.load(open(os.path.join(PKG, 'eval', 'labels', 'turnout_HR.json')))['labels']:
        g = geo['scenarios'][e['scenario']]
        h = g['h']
        set_geom(F_PX=f, F_TIMES_H=f * h, F_FOOT=f * (h + 0.09), CAM_H=h, V_H=g['v_h'], U_VP=g['u_vp'])
        lab = read_png(RG + 'labels/' + e['stem'] + '.png'); rail = read_png(RG + 'rail/' + e['stem'] + '.png')
        r, v = frame_result(lab, rail, C.OwnTrack(), P.V_H)
        r.update(label=e['label'], scenario=e['scenario'], stem=e['stem']); r['ring'] = ring_labels(v, lab) if r['flag'] else {}
        res.append(r)
    out['HR'] = res
    # HO: OSDaR23 (4 sequences on the server), constants of the prepared crops: f 4655, h 2.054 (osdar_prep docstring), VP (670.3, 355.3)
    res = []
    man = json.load(open(os.path.join(PKG, 'eval', 'labels', 'turnout_HO.json')))['labels']
    tracks = {}
    for e in man:
        h = 2.054
        set_geom(F_TIMES_H=BASE['F_PX'] * h, F_FOOT=BASE['F_PX'] * (h + 0.09), CAM_H=h)
        d = os.path.join(OSD, e['scenario'], 'seg')
        lab = read_png(d + '/labels/' + e['stem'] + '.png'); rail = read_png(d + '/rail/' + e['stem'] + '.png')
        tr = tracks.setdefault(e['scenario'], C.OwnTrack())
        r, v = frame_result(lab, rail, tr, None)
        r.update(label=e['label'], scenario=e['scenario'], stem=e['stem']); r['ring'] = ring_labels(v, lab) if r['flag'] else {}
        res.append(r)
    out['HO'] = res
    # HV: the ride, all 778 frames in order with a persistent OwnTrack (static horizon: no INS pitch here)
    set_geom()
    fr = list(csv.DictReader(open(os.path.join(MAIN, 'frames.csv'))))
    lab_by = {e['index']: e for e in json.load(open(os.path.join(PKG, 'eval', 'labels', 'turnout_HV.json')))['labels']}
    tr = C.OwnTrack()
    res = []
    for i, r_ in enumerate(fr):
        stem = f"{int(r_['index']):04d}_{r_['time_ms']}"
        lab = read_png(MAIN + '/tools/rails/seg_m2f/labels/' + stem + '.png'); rail = read_png(MAIN + '/tools/rails/seg_m2f/rail/' + stem + '.png')
        r, v = frame_result(lab, rail, tr, None)
        r['i'] = i
        if i in lab_by:
            r['label'] = lab_by[i]['label']
        res.append(r)
    out['HV'] = res
    json.dump(out, open(a.out, 'w'))
    print('wrote', a.out)


def metrics(rows, key='flag'):
    T = [r for r in rows if r['label'] == 'T']; Pp = [r for r in rows if r['label'] == 'P']; S = [r for r in rows if r['label'] == 'S']
    fl = [r for r in rows if r[key] and r['label'] in ('T', 'P', 'S')]
    return dict(nT=len(T), nP=len(Pp), nS=len(S), recall=(sum(r[key] for r in T) / len(T)) if T else None,
                precision=(sum(r['label'] == 'T' for r in fl) / len(fl)) if fl else None,
                flagged=len(fl), fpP=(sum(r[key] for r in Pp) / len(Pp)) if Pp else None, fpS=(sum(r[key] for r in S) / len(S)) if S else None)


def report(a):
    d = json.load(open(a.out))
    lines = ['# Turnout detection on the by-eye labelled sets (generated by eval/turnout_study.py report)', '',
             'Labels: eval/labels/turnout_*.json (T turnout, P parallel track only, S single, U unclear = excluded). flag = a v23 turnout zone with near edge <= 250 m; wide16 = v16 corridor-width cell >= 1.4 on >= 8 rows within 250 m.', '']
    pooled = [r for k in ('HR', 'HO') for r in d[k] if r['label'] != 'U']
    lines += ['| set | key | n T / P / S | recall (T) | precision | flagged | P flagged | S flagged |', '|---|---|---|---|---|---|---|---|']
    fmt = lambda x: '-' if x is None else f'{x:.2f}'
    for name, rows in (('HR', d['HR']), ('HO', d['HO']), ('HR+HO', pooled), ('HV (ride, in-sample)', [r for r in d['HV'] if 'label' in r])):
        for key in ('flag', 'wide16'):
            m = metrics(rows, key)
            lines.append(f"| {name} | {'v23 zone' if key == 'flag' else 'v16 wide'} | {m['nT']} / {m['nP']} / {m['nS']} | {fmt(m['recall'])} | {fmt(m['precision'])} | {m['flagged']} | {fmt(m['fpP'])} | {fmt(m['fpS'])} |")
    lines += ['', '## Share of followed rows (<= 250 m) in the v16 "wide" cell (corridor >= 1.4 w), v16 follower vs v23 overlap, mean over frames', '',
              '| set | label | frames | v16 | v23 |', '|---|---|---|---|---|']
    for name in ('HR', 'HO', 'HV'):
        for lab_ in ('T', 'P', 'S'):
            rr = [r for r in d[name] if r.get('label') == lab_]
            if rr:
                lines.append(f"| {name} | {lab_} | {len(rr)} | {np.mean([r['ws16'] for r in rr]):.3f} | {np.mean([r['ws23'] for r in rr]):.3f} |")
    # ride whole sequence: share of frames flagged, and the README intervals (in-sample)
    hv = d['HV']
    ivs = [(0, 8), (360, 470), (560, 700)]
    inside = [r for r in hv if any(a <= r['i'] <= b for a, b in ivs)]
    outside = [r for r in hv if not any(a <= r['i'] <= b for a, b in ivs)]
    lines += ['', '## Ride, all 778 frames against the intervals the label README gives (frames 0-8, 360-470, 560-700; in-sample)', '',
              '| | frames | v23 flagged | v16 wide |', '|---|---|---|---|',
              f"| inside the intervals | {len(inside)} | {sum(r['flag'] for r in inside)} | {sum(r['wide16'] for r in inside)} |",
              f"| outside | {len(outside)} | {sum(r['flag'] for r in outside)} | {sum(r['wide16'] for r in outside)} |",
              f"| fallback frames (no own-track model) | {sum(not r['own_ok'] for r in hv)} of {len(hv)} | | |"]
    # object identifier: ring label histogram, flagged frames
    import collections
    cls = json.load(open(MAIN + '/eval/external/railgoerl24/seg/classes.json')) if os.path.exists(MAIN + '/eval/external/railgoerl24/seg/classes.json') else {}
    tot = collections.Counter()
    for k in ('HR', 'HO'):
        for r in d[k]:
            for i, c in r.get('ring', {}).items():
                tot[int(i)] += c
    s = sum(tot.values()) or 1
    names = {int(k): v for k, v in cls.get('id2label', {}).items()}
    lines += ['', '## Segmenter labels in a 6 px ring around the excess of flagged frames (HR + HO)', '', '| class | share of ring pixels |', '|---|---|']
    for i, c in tot.most_common(8):
        lines.append(f'| {i} {names.get(i, "")} | {c / s:.2f} |')
    open(a.out.replace('.json', '.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd'); ap.add_argument('--sol', default='solution_v23')
    ap.add_argument('--out', default=os.path.join(PKG, 'eval', 'out', 'turnout_detect.json'))
    a = ap.parse_args()
    {'detect': detect, 'report': report}[a.cmd](a)
