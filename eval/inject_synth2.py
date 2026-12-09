"""Varied synthetic scenarios (held-out; DECISIONS #37): objects of different kinds and sizes (eval/synth_objects.py),
each planted at the position of a radar track that is a TRANSPLANT of a real radar track of a comparable object.

Radar transplant: a real track (T0..T4) is described by what the radar did at each range R it reported: measured or
stale repeat, RCS, and the range residual about the still-object fit (s_meas - median s). For a synthetic object at
odometer position s, each real radar report time t gives Z = s - odo(t); the source report whose R is nearest Z is
copied (stale repeat -> repeat our last value; measured -> range Z + its residual, its RCS). Beyond the source's first
range the track does not exist yet; closer than the source's last range (the ride ended) the nearest entry is reused.
So the borrowed track keeps its real detection range, gaps, staleness, RCS and noise, at the new place.

The image paste goes exactly at that s (foot point from the hindsight INS path, eval/inject_synth.py place()), scaled
to F * height_m * scale / Z. Frames 0-449 (clear block), JPEG q90; segmentation must then be re-run on the GPU.

Scenarios are pre-registered below (fixed content / seed) before any run of the solution on them:
  scenC  block 0.6 m on track (T2 radar) / tripod (T0) / radar-only ground-feature track (T2, nothing visible)
  scenD  orange barrier (T4: radar only below 109 m) / drum (T0) / person 3 m BESIDE the track (T3, non-hazard)
  scenE  person + drum side by side at the SAME position (one T3 track) / small block 0.3 m (T2) far out
  scenG  clusters: 3 objects within 12 m (2 radar tracks); block 10 m before two persons side by side (radar on the
         persons only); a person 4 m behind another (one track, T1 = the real shadowed far person)
  scenF  four random objects (kind, size x0.7-1.3, position, lateral) with their kind's radar source, seed 37
    python eval/inject_synth2.py            -> eval/synth/scenC..scenF/
"""
import csv, json, os, shutil, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import inject_synth as IS
import label_crops as LC
import synth_objects as SO

PKG, OUT, BLOCK, F = IS.PKG, IS.OUT, IS.BLOCK, IS.F
TID = {'T0': 0, 'T1': 1, 'T2': 2, 'T3': 3, 'T4': 4}
ON_TRACK_M = 1.0          # |lateral| up to this = on the track (hazard); farther = beside (non-hazard)


def source_tracks():
    """Per real track: list of (R, measured, rcs, residual) over the reports it appears in."""
    R = json.load(open(os.path.join(PKG, 'radar.json')))
    meas = {}
    for rep in R:
        for d in rep['detections']:
            meas.setdefault(d['track_id'], {})[d['last_update_time_ms']] = (d['range_m'], d['rcs_dbsm'])
    s_obj = {}
    for tid, m in meas.items():
        tu = np.array(sorted(m)); rr = np.array([m[k][0] for k in tu])
        s_obj[tid] = float(np.median(rr + np.interp(tu, LC.ride.t, LC.ride.odo)))
    out = {}
    for rep in R:
        t = rep['time_ms']
        for d in rep['detections']:
            tid = d['track_id']
            measured = d['last_update_time_ms'] == t
            res = d['range_m'] + float(np.interp(d['last_update_time_ms'], LC.ride.t, LC.ride.odo)) - s_obj[tid]
            Zt = s_obj[tid] - float(np.interp(t, LC.ride.t, LC.ride.odo))
            out.setdefault(tid, []).append((Zt, measured, d['rcs_dbsm'], res))
    return {tid: np.array(v, dtype=float) for tid, v in out.items()}


def transplant(reports, src, tid_new, s_new):
    zmax = src[:, 0].max(); st = dict(last=None, n=0, age0=None)
    for rep in reports:
        t = rep['time_ms']
        Z = s_new - float(np.interp(t, LC.ride.t, LC.ride.odo))
        if Z > zmax or Z < 1:
            continue
        k = int(np.argmin(np.abs(src[:, 0] - Z)))
        _, measured, rcs, res = src[k]
        if not measured:
            if st['last'] is not None:
                rep['detections'].append(dict(st['last']))
            continue
        st['n'] += 1; st['age0'] = st['age0'] or t
        d = dict(track_id=tid_new, range_m=round(Z + res, 2), rcs_dbsm=round(float(rcs), 2), detected_count=st['n'],
                 track_age_s=round((t - st['age0']) / 1000.0, 2), last_update_time_ms=t)
        st['last'] = d; rep['detections'].append(d)


def make(name, objects, tracks, lib, src):
    """objects: dict(name, kind, s, lat, scale). tracks: dict(tid, s, source, label=None|dict(name, class, hazard))."""
    base = os.path.join(OUT, name); fd = os.path.join(base, 'frames')
    shutil.rmtree(base, ignore_errors=True); os.makedirs(fd)
    t_end = LC.frames[BLOCK[-1]][1] + 1; t_beg = LC.frames[BLOCK[0]][1] - 6000
    with open(os.path.join(base, 'frames.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['index', 'time_ms', 'file'])
        for i in BLOCK:
            _, t, fn = LC.frames[i]
            img = cv2.imread(os.path.join(PKG, fn))
            for ob in sorted(objects, key=lambda o: -o['s']):                 # far first, near pasted over it
                p = IS.place(i, ob['s'], ob['lat'])
                if p:
                    o = lib[ob['kind']]
                    IS.paste(img, o['img'], p['u'], p['v'], F * o['height_m'] * ob['scale'] / p['Z'])
            IS.write_jpg(os.path.join(fd, IS.stem(i) + '.jpg'), img)
            w.writerow([i, t, f'frames/{IS.stem(i)}.jpg'])
    with open(os.path.join(PKG, 'ins.csv'), newline='') as fi, open(os.path.join(base, 'ins.csv'), 'w', newline='') as fo:
        r = csv.reader(fi); w = csv.writer(fo); w.writerow(next(r))
        for row in r:
            if t_beg <= int(row[0]) <= t_end:
                w.writerow(row)
    reps = [r for r in json.load(open(os.path.join(PKG, 'radar.json'))) if t_beg <= r['time_ms'] <= t_end]
    for tr in tracks:
        transplant(reps, src[TID[tr['source']]], tr['tid'], tr['s'])
    json.dump(reps, open(os.path.join(base, 'radar.json'), 'w'), indent=0)
    # labels: one per distinct position; objects at the same s share one label (a person there makes it 'person')
    labels = {}
    # one label per distinct position (objects side by side at the same s share it); cluster members at different
    # positions get their own labels, so rows on any member are scored against that member (DECISIONS #38 fix)
    gmin = {}
    for ob in objects:
        g = round(ob['s'], 1); gmin[g] = min(gmin.get(g, 1e9), ob['s'])
    for ob in sorted(objects, key=lambda o: o['s']):
        k = round(ob['s'], 1); on = abs(ob['lat']) <= ON_TRACK_M; o = lib[ob['kind']]
        L = labels.setdefault(k, dict(name=ob['name'], s_label_m=gmin[k], **{'class': 'beside'}, hazard=False))
        if on:
            if not L['hazard']:
                L.update(name=ob['name'], **{'class': o['cls']}, hazard=True)
            elif o['cls'] == 'person':
                L['class'] = 'person'
            if L['name'] != ob['name'] and ob['name'] not in L['name']:
                L['name'] = L['name'] + '+' + ob['name']
    for tr in tracks:
        if tr.get('label'):
            labels.setdefault(round(tr['s'], 1), dict(s_label_m=tr['s'], **tr['label']))
    real = json.load(open(os.path.join(PKG, 'eval', 'labels', 'objects.json')))['objects']
    json.dump({'objects': list(labels.values()) + real}, open(os.path.join(base, 'labels.json'), 'w', encoding='utf-8'), indent=1)
    json.dump(dict(objects=objects, tracks=tracks, labels_ready=True), open(os.path.join(base, 'truth.json'), 'w', encoding='utf-8'), indent=1)
    print(name, 'written:', [(l['name'], l['class'], l['hazard'], l['s_label_m']) for l in labels.values()])


def random_scene(lib, seed=37, n=4):
    r = np.random.default_rng(seed); kinds = sorted(lib); objs, tracks, ss = [], [], []
    while len(objs) < n:
        s = float(r.uniform(450, 900))
        if any(abs(s - x) < 60 for x in ss):
            continue
        ss.append(s); k = str(r.choice(kinds))
        objs.append(dict(name=f'R{len(objs) + 1}_{k}', kind=k, s=round(s, 1), lat=round(float(r.uniform(-0.7, 0.7)), 2),
                         scale=round(float(r.uniform(0.7, 1.3)), 2)))
        tracks.append(dict(tid=40 + len(objs), s=round(s, 1), source=lib[k]['radar']))
    return objs, tracks


SCENES = {
    'scenC': ([dict(name='C_block', kind='block', s=560.0, lat=0.0, scale=1.0),
               dict(name='C_tripod', kind='tripod', s=760.0, lat=0.2, scale=1.0)],
              [dict(tid=21, s=560.0, source='T2'), dict(tid=22, s=760.0, source='T0'),
               dict(tid=23, s=660.0, source='T2', label=dict(name='C_ground', **{'class': 'ground'}, hazard=False))]),
    'scenD': ([dict(name='D_barrier', kind='barrier', s=600.0, lat=0.0, scale=1.0),
               dict(name='D_drum', kind='drum', s=720.0, lat=0.3, scale=1.0),
               dict(name='D_beside', kind='person_a', s=520.0, lat=3.0, scale=1.0)],
              [dict(tid=24, s=600.0, source='T4'), dict(tid=25, s=720.0, source='T0'), dict(tid=26, s=520.0, source='T3')]),
    'scenE': ([dict(name='E_person', kind='person_b', s=640.0, lat=-0.5, scale=1.0),
               dict(name='E_drum', kind='drum', s=640.0, lat=0.6, scale=1.0),
               dict(name='E_small', kind='block', s=840.0, lat=0.0, scale=0.5)],
              [dict(tid=27, s=640.0, source='T3'), dict(tid=28, s=840.0, source='T2')]),
    'scenG': ([dict(name='G1_person', kind='person_a', s=560.0, lat=-0.4, scale=1.0, group='G1'),
               dict(name='G1_drum', kind='drum', s=564.0, lat=0.5, scale=1.0, group='G1'),
               dict(name='G1_barrier', kind='barrier', s=572.0, lat=0.0, scale=1.0, group='G1'),
               dict(name='G2_block', kind='block', s=700.0, lat=0.0, scale=1.0, group='G2'),
               dict(name='G2_left', kind='person_b', s=710.0, lat=-0.6, scale=1.0, group='G2'),
               dict(name='G2_right', kind='person_a', s=710.0, lat=0.6, scale=0.95, group='G2'),
               dict(name='G3_front', kind='person_b', s=820.0, lat=0.1, scale=1.0, group='G3'),
               dict(name='G3_behind', kind='person_a', s=824.0, lat=0.3, scale=1.05, group='G3')],
              [dict(tid=31, s=560.0, source='T3'), dict(tid=32, s=572.0, source='T4'), dict(tid=33, s=710.0, source='T3'),
               dict(tid=34, s=820.0, source='T1')]),
}


if __name__ == '__main__':
    lib = SO.library(); src = source_tracks()
    print({k: (round(v[:, 0].max()), round(v[:, 0].min()), int(v[:, 1].sum()), len(v)) for k, v in src.items()})
    scenes = dict(SCENES); scenes['scenF'] = random_scene(lib)
    only = sys.argv[1:]
    for name, (objs, trs) in scenes.items():
        if only and name not in only:
            continue
        make(name, objs, trs, lib, src)
