"""Synthetic object injection (offline evaluation; audit M3).

Pastes real person cut-outs into frames of the pre-registered clear block (frames 0-449, before any labelled
hazard is within ~400 m) at chosen along-track positions, then re-encodes as JPEG (quality ~90, estimated from
the dataset's quantisation tables). The segmentation is then re-run on the composites (GPU server), so mask
holes and labels are produced by the model, not assumed.

Outputs (eval/synth/):
  fit/      one random paste per frame (range 40-900 m, random lateral offset, half colour-shifted), meta.json.
            Cut-outs from the NEAR person only. Used to fit P(cue | object) (eval/fit_cue_llr.py).
  scenA/    a full inject.py package (frames.csv, ins.csv, radar.json, frames/) for frames 0-449 with:
              P1 at s=600 m, visible, radar track like a real one;
              P2 at s=820 m, lower 60 % hidden (as behind a low object), radar stops measuring it at 350 m
                 (as the far person in the real ride) and repeats the stale value;
              phantom radar track at s=700 m with nothing in the image (like a radar false track).
  scenB/    same frames, one person P3 at s=650 m, visible, with NO radar track (camera-only path),
            and P4 at s=780 m visible with a radar track that starts late (first measured at 250 m).
            Scenario cut-outs come from the FAR person only (leave-one-person-out with respect to fit/).
Placement uses the train's later INS path (hindsight) so pastes follow the real track curvature and grade.
"""
import csv
import json
import os
import shutil
import sys

import cv2
import numpy as np
from PIL import Image

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
import label_crops as LC  # noqa: E402

OUT = os.path.join(PKG, 'eval', 'synth')
SEG = os.path.join(PKG, 'tools', 'rails', 'seg_m2f')
BLOCK = range(0, 450)
JPEG_Q = 90
PITCH_FIX_PX = 5.5
K_PITCH = LC.cal['ins_pitch_in_image']['expected_px_per_deg']
PERSON_IDS = (19, 20, 21, 22)
F = LC.cal['f_px']['value']
rng = np.random.default_rng(20261207)


def stem(i):
    return os.path.splitext(os.path.basename(LC.frames[i][2]))[0]


def cutout(i, u_hint, min_h=60):
    """Person cut-out (BGRA) from frame i: the person-labelled blob whose centre is nearest u_hint."""
    img = cv2.imread(os.path.join(PKG, LC.frames[i][2]))
    lab = np.array(Image.open(os.path.join(SEG, 'labels', stem(i) + '.png')))
    m = np.isin(lab, PERSON_IDS).astype(np.uint8)
    n, cc, st, ce = cv2.connectedComponentsWithStats(m, 8)
    best = min((k for k in range(1, n) if st[k][3] >= min_h), key=lambda k: abs(ce[k][0] - u_hint))
    x, y, w, h, _ = st[best]
    alpha = (cc[y:y + h, x:x + w] == best).astype(np.uint8) * 255
    alpha = cv2.erode(alpha, np.ones((3, 3), np.uint8))           # drop the 1-px label halo
    return np.dstack([img[y:y + h, x:x + w], alpha])


NEAR_CUTS = [(700, 705), (710, 718)]       # (frame, blob centre column): near person (radar T3)
FAR_CUTS = [(720, 638), (750, 622)]        # far person (radar T1)


def hue_shift(bgra, dh):
    hsv = cv2.cvtColor(bgra[:, :, :3], cv2.COLOR_BGR2HSV)
    hsv[:, :, 0] = (hsv[:, :, 0].astype(int) + dh) % 180
    return np.dstack([cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR), bgra[:, :, 3]])


def paste(img, cut, u, v, hp, keep_top=1.0, lateral_px=0.0):
    """Paste so the feet (bottom centre) land on (u + lateral_px, v), scaled to hp px tall."""
    h, w = cut.shape[:2]
    s = hp / h
    nw, nh = max(1, int(round(w * s))), max(2, int(round(h * s)))
    c = cv2.resize(cut, (nw, nh), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    c = cv2.GaussianBlur(c, (0, 0), 0.6)                           # optics/atmosphere softness of distant objects
    if keep_top < 1.0:                                             # lower part hidden behind something
        c = c[:max(1, int(round(nh * keep_top)))]
        nh = c.shape[0]
        v = v - int(round(hp * (1 - keep_top)))
    x0, y0 = int(round(u + lateral_px - nw / 2)), int(round(v - (hp if keep_top >= 1 else nh) + 1))
    if keep_top < 1.0:
        y0 = int(round(v - nh + 1))
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(img.shape[1], x0 + nw), min(img.shape[0], y0 + nh)
    if X1 <= X0 or Y1 <= Y0:
        return False
    sub = c[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    a = sub[:, :, 3:4].astype(np.float32) / 255.0
    img[Y0:Y1, X0:X1] = (a * sub[:, :, :3] + (1 - a) * img[Y0:Y1, X0:X1]).astype(np.uint8)
    return True


def place(i, s, lat_m=0.0):
    """Foot point of an object at odometer position s (and lateral offset) in frame i; None if not visible."""
    _, t, _ = LC.frames[i]
    Z = s - LC.ride.at(t - LC.LAT_MS)['odo']
    if Z < 25:
        return None
    uv = LC.project_s(t, Z)
    if not uv:
        return None
    u, v = uv
    # the mounting fit behind project_s (tools/rails) sits a constant 5.5 px above the calibrated horizon at all
    # ranges (eval/grade_effect.py); the calibration's horizon is measured directly from the rails' convergence,
    # so that constant is removed and only the path's grade variation (+-4 px) is kept (DECISIONS #12)
    v = v + PITCH_FIX_PX
    # the camera pitches with the train: content moves down 81.2 px per degree of INS pitch (tools/calib); the path
    # projection keeps the camera fixed, so add the body pitch relative to the ride mean (DECISIONS #23)
    st = LC.ride.at(t - LC.LAT_MS)
    v = v + K_PITCH * (st['pitch'] - LC.ride.pitch_mean)
    return dict(Z=Z, u=u + F * lat_m / Z, v=v, hp=F * 1.75 / Z)


def write_jpg(path, img):
    cv2.imwrite(path, img, [cv2.IMWRITE_JPEG_QUALITY, JPEG_Q])


def make_fit():
    d = os.path.join(OUT, 'fit', 'frames'); os.makedirs(d, exist_ok=True)
    cuts = [cutout(*c) for c in NEAR_CUTS]
    meta = []
    for i in BLOCK:
        img = cv2.imread(os.path.join(PKG, LC.frames[i][2]))
        odo = LC.ride.at(LC.frames[i][1] - LC.LAT_MS)['odo']
        Z = float(np.exp(rng.uniform(np.log(40), np.log(900))))
        lat = float(rng.uniform(-0.6, 0.6))
        p = place(i, odo + Z, lat)
        cut = cuts[i % 2]
        shifted = bool(rng.random() < 0.5)
        if shifted:
            cut = hue_shift(cut, int(rng.integers(40, 140)))
        ok = p is not None and paste(img, cut, p['u'], p['v'], p['hp'])
        write_jpg(os.path.join(d, stem(i) + '.jpg'), img)
        meta.append(dict(index=i, time_ms=LC.frames[i][1], stem=stem(i), pasted=bool(ok), Z_cam=p['Z'] if p else None,
                         s=odo + Z, lat_m=lat, hp=p['hp'] if p else None, u=p['u'] if p else None,
                         v=p['v'] if p else None, hue_shifted=shifted, cut=NEAR_CUTS[i % 2]))
    json.dump(meta, open(os.path.join(OUT, 'fit', 'meta.json'), 'w'), indent=0)
    print('fit:', sum(m['pasted'] for m in meta), 'pastes')


def real_track_noise():
    """Residuals and RCS of the real radar tracks around their still-object fit (to resample from)."""
    R = json.load(open(os.path.join(PKG, 'radar.json')))
    res, rcs = [], []
    by = {}
    for r in R:
        for dd in r['detections']:
            by.setdefault(dd['track_id'], {})[dd['last_update_time_ms']] = (dd['range_m'], dd['rcs_dbsm'])
    for tid, m in by.items():
        tu = np.array(sorted(m)); rr = np.array([m[k][0] for k in tu])
        s = rr + np.interp(tu, LC.ride.t, LC.ride.odo)
        res += list(s - np.median(s)); rcs += [m[k][1] for k in tu]
    return np.array(res), np.array(rcs)


def make_package(name, objects, tracks):
    """objects: list of dict(s, lat, cut, keep_top). tracks: list of dict(tid, s, start_Z, stale_below_Z, p_meas, rcs_shift)."""
    base = os.path.join(OUT, name); fd = os.path.join(base, 'frames'); os.makedirs(fd, exist_ok=True)
    t_end = LC.frames[BLOCK[-1]][1] + 1
    t_beg = LC.frames[BLOCK[0]][1] - 6000
    with open(os.path.join(base, 'frames.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['index', 'time_ms', 'file'])
        for i in BLOCK:
            _, t, fn = LC.frames[i]
            img = cv2.imread(os.path.join(PKG, fn))
            for ob in objects:
                p = place(i, ob['s'], ob.get('lat', 0.0))
                if p:
                    paste(img, ob['cut'], p['u'], p['v'], p['hp'], keep_top=ob.get('keep_top', 1.0))
            write_jpg(os.path.join(fd, stem(i) + '.jpg'), img)
            w.writerow([i, t, f'frames/{stem(i)}.jpg'])
    # INS: the real file, cut to the block
    with open(os.path.join(PKG, 'ins.csv'), newline='') as fi, open(os.path.join(base, 'ins.csv'), 'w', newline='') as fo:
        r = csv.reader(fi); w = csv.writer(fo); w.writerow(next(r))
        for row in r:
            if t_beg <= int(row[0]) <= t_end:
                w.writerow(row)
    # radar: the real reports in the block plus synthetic detections
    res, rcs = real_track_noise()
    R = [r for r in json.load(open(os.path.join(PKG, 'radar.json'))) if t_beg <= r['time_ms'] <= t_end]
    state = {}
    for rep in R:
        t = rep['time_ms']
        odo = float(np.interp(t, LC.ride.t, LC.ride.odo))
        for tr in tracks:
            Z = tr['s'] - odo
            st = state.setdefault(tr['tid'], dict(started=False, last=None, n=0, age0=None))
            if Z > tr['start_Z'] or Z < 1:
                continue
            if Z < tr.get('stale_below_Z', -1) and st['last'] is not None:
                rep['detections'].append(dict(st['last']))                 # stale repeat, as the real far person
                continue
            if rng.random() > tr.get('p_meas', 0.93):
                if st['last'] is not None:
                    rep['detections'].append(dict(st['last']))
                continue
            st['n'] += 1
            st['age0'] = st['age0'] or t
            d = dict(track_id=tr['tid'], range_m=round(Z + float(rng.choice(res)), 2),
                     rcs_dbsm=round(float(rng.choice(rcs)) + tr.get('rcs_shift', 0.0), 2), detected_count=st['n'],
                     track_age_s=round((t - st['age0']) / 1000.0, 2), last_update_time_ms=t)
            st['last'] = d
            rep['detections'].append(d)
    json.dump(R, open(os.path.join(base, 'radar.json'), 'w'), indent=0)
    json.dump(dict(objects=[{k: v for k, v in o.items() if k != 'cut'} for o in objects], tracks=tracks),
              open(os.path.join(base, 'truth.json'), 'w'), indent=1)
    print(name, 'written')


if __name__ == '__main__':
    shutil.rmtree(OUT, ignore_errors=True)
    make_fit()
    far = [cutout(*c) for c in FAR_CUTS]
    make_package('scenA',
                 objects=[dict(name='P1', s=600.0, lat=0.1, cut=far[0]),
                          dict(name='P2', s=820.0, lat=-0.2, cut=far[1], keep_top=0.4)],
                 tracks=[dict(tid=11, s=600.0, start_Z=810.0, p_meas=0.93),
                         dict(tid=12, s=820.0, start_Z=800.0, stale_below_Z=350.0, p_meas=0.93),
                         dict(tid=13, s=700.0, start_Z=790.0, p_meas=0.9, rcs_shift=0.0, phantom=True)])
    make_package('scenB',
                 objects=[dict(name='P3', s=650.0, lat=0.0, cut=hue_shift(far[0], 90)),
                          dict(name='P4', s=780.0, lat=0.3, cut=far[1])],
                 tracks=[dict(tid=14, s=780.0, start_Z=250.0, p_meas=0.93)])
